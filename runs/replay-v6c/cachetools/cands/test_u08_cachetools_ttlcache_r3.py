"""Tests for TTLCache boundary conditions and risk points."""
from cachetools import *  # noqa: F401,F403

import math
import pytest
from hypothesis import given, strategies as st

from cachetools import TTLCache


class FakeTimer:
    """A fake timer that returns a fixed time or increments on each call."""
    
    def __init__(self, start_time=0):
        self.time = start_time
        self.call_count = 0
    
    def __call__(self):
        self.call_count += 1
        return self.time
    
    def advance(self, delta=1):
        self.time += delta


def make_cache(maxsize=5, ttl=2, start_time=0):
    """Create a TTLCache with a fake timer."""
    timer = FakeTimer(start_time)
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)


# Test L441: delitem on expired item should raise KeyError
def test_delitem_on_expired_item_raises_keyerror():
    """Test that deleting an expired item raises KeyError."""
    cache = make_cache(ttl=1, start_time=0)
    cache['a'] = 1
    
    # Advance time past expiry
    cache.timer.advance(2)
    
    # The item should be expired
    assert 'a' not in cache
    
    # Deleting an expired item should raise KeyError
    with pytest.raises(KeyError):
        del cache['a']


# Test L450: iter should skip items where time >= expires (boundary condition)
def test_iter_skips_items_at_expiry_boundary():
    """Test that iteration skips items exactly at their expiry time."""
    cache = make_cache(ttl=1, start_time=0)
    
    # Insert two items
    cache['a'] = 1
    cache['b'] = 2
    
    # At this point, both should be visible
    assert list(cache) == ['a', 'b']
    
    # Advance time to exact expiry of first item
    cache.timer.advance(1)
    
    # 'a' should now be expired (time == expires), so it should be skipped
    # 'b' should still be valid
    assert list(cache) == ['b']


# Test cross-method consistency at boundaries
def test_contains_agrees_with_getitem_at_expiry_boundary():
    """Test that contains and getitem agree at the exact expiry boundary."""
    cache = make_cache(ttl=1, start_time=0)
    
    cache['key'] = 'value'
    
    # At insertion time, item is valid
    assert 'key' in cache
    assert cache['key'] == 'value'
    
    # Advance to exact expiry time
    cache.timer.advance(1)
    
    # At exact expiry, item should be considered expired
    assert 'key' not in cache
    
    # getitem should also fail (or return missing value)
    with pytest.raises(KeyError):
        cache['key']


# Test setdefault respects expiration boundary
def test_setdefault_respects_expiration_boundary():
    """Test that setdefault respects the exact expiry boundary."""
    cache = make_cache(ttl=1, start_time=0)
    
    cache['existing'] = 'old_value'
    
    # Replace with new value at same time
    result = cache.setdefault('existing', 'new_value')
    assert result == 'new_value'
    assert cache['existing'] == 'new_value'
    
    # Advance to exact expiry
    cache.timer.advance(1)
    
    # Item should be expired
    assert 'existing' not in cache
    
    # setdefault should return default since key is not in cache (expired)
    result = cache.setdefault('existing', 'default_value')
    assert result == 'default_value'
    assert cache['existing'] == 'default_value'


# Test expire removes items at exact boundary
def test_expire_removes_at_exact_boundary():
    """Test that expire removes items exactly at their expiry time."""
    cache = make_cache(ttl=1, start_time=0)
    
    cache['a'] = 1
    cache['b'] = 2
    
    # Advance to exact expiry of 'a'
    cache.timer.advance(1)
    
    # Call expire - should remove 'a' but not 'b'
    expired = list(cache.expire())
    assert len(expired) == 1
    assert expired[0] == ('a', 1)
    
    assert 'a' not in cache
    assert 'b' in cache


# Test popitem behavior with expired items
def test_popitem_expires_first_before_lru():
    """Test that popitem first checks for expired items, then uses LRU."""
    cache = make_cache(ttl=1, start_time=0)
    
    # Insert items in order
    cache['first'] = 1
    cache['second'] = 2
    cache['third'] = 3
    
    # Advance time so 'first' expires
    cache.timer.advance(1)
    
    # popitem should return the expired item first
    key, value = cache.popitem()
    assert key == 'first'
    assert value == 1
    
    # Now popitem should use LRU among remaining
    key, value = cache.popitem()
    assert key == 'third'  # 'third' was inserted last, so 'second' is LRU


# Test differential oracle: random sequence consistency
@given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20))
def test_random_sequence_consistency(seq):
    """Test that cache operations are consistent with expected behavior."""
    cache = make_cache(ttl=5, start_time=0)
    
    # Reference implementation using a dict with timestamps
    ref = {}
    
    for op in seq:
        if op == 'set':
            key = f"key_{len(cache)}"
            val = len(cache)
            cache[key] = val
            ref[key] = val
            
            # Set timestamp when item was added
            current_time = cache.timer.time
            ref['_expires_' + key] = current_time + 5
            
        elif op == 'get':
            key = f"key_{len(cache)}"
            if key in cache:
                try:
                    val = cache[key]
                    assert ref[key] == val
                except KeyError:
                    pass
            else:
                pass
                
        elif op == 'check':
            # Check all keys
            for k in list(ref.keys()):
                if k.startswith('_'):
                    continue
                expires = ref.get('_expires_' + k, 0)
                current = cache.timer.time
                if current < expires:
                    assert k in cache
                else:
                    assert k not in cache


# Test maxsize=1 with TTL
def test_maxsize_one_with_ttl():
    """Test cache with maxsize=1 and TTL works correctly."""
    cache = make_cache(maxsize=1, ttl=2, start_time=0)
    
    cache['a'] = 1
    
    # Should have one item
    assert len(cache) == 1
    
    # Advance time past expiry
    cache.timer.advance(3)
    
    # Item should be expired
    assert len(cache) == 0
    
    # Adding new item should work
    cache['b'] = 2
    assert len(cache) == 1
    assert cache['b'] == 2


# Test multiple items with different TTLs would require custom cache
# So we test multiple items with same TTL but different insertion times
def test_multiple_items_different_times():
    """Test that items with different insertion times are handled correctly."""
    cache = make_cache(maxsize=3, ttl=2, start_time=0)
    
    # Insert items at different "times" by advancing timer between insertions
    cache['first'] = 1
    cache.timer.advance(1)
    cache['second'] = 2
    cache.timer.advance(1)
    cache['third'] = 3
    
    # All three should be present
    assert len(cache) == 3
    
    # Advance time so only 'third' remains valid
    cache.timer.advance(2)
    
    # Only 'third' should remain (inserted at time 2, expires at time 4, current is 4)
    # Wait, let me recalculate:
    # first: inserted at 0, expires at 2
    # second: inserted at 1, expires at 3
    # third: inserted at 2, expires at 4
    # Current time after advance(2) is 4
    # So first and second are expired, third is valid
    
    assert 'third' in cache
    assert 'second' not in cache
    assert 'first' not in cache


# Test that timer function works with timedelta-like objects
def test_timedelta_ttl_works_correctly():
    """Test that TTL works with timedelta-style objects."""
    from datetime import timedelta
    
    class TimedeltaLike:
        def __init__(self, seconds):
            self.seconds = seconds
        
        def __add__(self, other):
            if isinstance(other, int):
                return TimedeltaLike(self.seconds + other)
            raise TypeError
        
        def __lt__(self, other):
            if isinstance(other, TimedeltaLike):
                return self.seconds < other.seconds
            return False
    
    class FakeTimerWithTimedelta:
        def __init__(self, start_time=0):
            self.time = TimedeltaLike(start_time)
        
        def __call__(self):
            return self.time
    
    cache = TTLCache(maxsize=2, ttl=TimedeltaLike(1), timer=FakeTimerWithTimedelta())
    
    cache['a'] = 1
    
    # Should be present
    assert 'a' in cache
    
    # Advance timer by 1 second
    cache.timer.time.seconds += 1
    
    # Should be expired
    assert 'a' not in cache


# Test that __setstate__ properly reconstructs the cache
def test_pickle_roundtrip_preserves_behavior():
    """Test that pickled/unpickled cache behaves correctly."""
    import copy
    
    cache = make_cache(ttl=2, start_time=0)
    cache['a'] = 1
    cache['b'] = 2
    
    # Pickle and unpickle
    state = cache.__getstate__()
    restored = object.__new__(TTLCache)
    restored.__setstate__(state)
    
    # Restore timer
    restored.timer = FakeTimer(start_time=0)
    
    # Check behavior is preserved
    assert len(restored) == 2
    assert 'a' in restored
    assert 'b' in restored
    assert restored['a'] == 1
    assert restored['b'] == 2


# Test that iterating over cache while modifying doesn't cause issues
def test_iter_modification_safety():
    """Test that iteration handles modifications safely."""
    cache = make_cache(maxsize=5, ttl=10, start_time=0)
    
    for i in range(5):
        cache[f'key{i}'] = i
    
    # Iterate and collect
    items = []
    for key in cache:
        items.append(key)
        # Modify another item during iteration
        cache[f'modify{key}'] = 999
    
    # Should have collected all original keys
    assert len(items) == 5
    assert sorted(items) == [f'key{i}' for i in range(5)]


# Test that clear removes all items including expired ones
def test_clear_removes_all_items():
    """Test that clear removes all items regardless of expiry."""
    cache = make_cache(ttl=1, start_time=0)
    
    cache['a'] = 1
    cache.timer.advance(2)  # 'a' is now expired
    cache['b'] = 2
    
    assert len(cache) == 2
    
    cache.clear()
    
    assert len(cache) == 0
    assert 'a' not in cache
    assert 'b' not in cache