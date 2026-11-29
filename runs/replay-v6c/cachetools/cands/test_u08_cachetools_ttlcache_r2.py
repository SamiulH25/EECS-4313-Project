from cachetools import *  # noqa: F401,F403
import math
import pickle
import pytest
from hypothesis import given, strategies as st

from cachetools import TTLCache


class FakeTimer:
    def __init__(self, start=0):
        self.start = start
        self.value = start
        self.locked = False

    def __call__(self):
        return self.value

    def tick(self):
        self.value += 1

    def freeze_at(self, t):
        self.value = t

    @property
    def time(self):
        return self.value


def make_cache(maxsize=3, ttl=1.0, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)


# Test 1: __contains__ at exact expiry boundary (L408 risk point)
def test_contains_at_exact_expiry_boundary():
    """Items should be included exactly at their expiry time."""
    cache = make_cache(ttl=1.0)
    cache[1] = 100
    
    # At t=0, item inserted, expires at t=1.0
    assert 1 in cache
    assert cache[1] == 100
    
    # At t=1.0, item should still be valid (expires AT 1.0, not before)
    cache.timer.freeze_at(1.0)
    assert 1 in cache
    assert cache[1] == 100
    
    # At t=1.0 + epsilon, item should be expired
    cache.timer.freeze_at(1.0 + 0.0001)
    assert 1 not in cache


# Test 2: __getitem__ at exact expiry boundary (L416 risk point)
def test_getitem_at_exact_expiry_boundary():
    """get should succeed exactly at expiry time."""
    cache = make_cache(ttl=1.0)
    cache[1] = 100
    
    # At t=1.0, should still get the value
    cache.timer.freeze_at(1.0)
    val = cache[1]
    assert val == 100


# Test 3: __delitem__ on item exactly at expiry (L441 risk point)
def test_delitem_at_exact_expiry_boundary():
    """del should succeed for items that haven't expired yet (at exact time)."""
    cache = make_cache(ttl=1.0)
    cache[1] = 100
    
    # At t=1.0, item is still valid, del should work
    cache.timer.freeze_at(1.0)
    del cache[1]
    assert 1 not in cache


# Test 4: __iter__ skips expired items correctly (L450 risk point)
def test_iter_skips_expired_items_at_boundary():
    """Iterator should skip items that are expired."""
    cache = make_cache(ttl=1.0)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    
    # All items expire at t=1.0
    cache.timer.freeze_at(1.0)
    
    # Items 1 and 2 were inserted earlier, so they've expired
    # Item 3 was just inserted, so it's fresh
    assert list(cache) == [3]


# Test 5: expire() removes items at exact boundary (L482 risk point)
def test_expire_removes_at_exact_boundary():
    """expire() should remove items that have expired."""
    cache = make_cache(ttl=1.0)
    cache[1] = 100
    cache[2] = 200
    
    # Freeze at expiry time - both items should expire
    cache.timer.freeze_at(1.0)
    
    expired = list(cache.expire())
    assert len(expired) == 2
    assert set(expired) == {(1, 100), (2, 200)}


# Test 6: cross-method consistency at expiry boundary
def test_contains_agrees_with_getitem_at_expiry():
    """k in c should agree with c[k] at expiry boundary."""
    cache = make_cache(ttl=1.0)
    cache[1] = 100
    
    # Exactly at expiry
    cache.timer.freeze_at(1.0)
    
    # Should still be accessible
    assert 1 in cache
    assert cache[1] == 100
    
    # Just after expiry
    cache.timer.freeze_at(1.0 + 0.0001)
    
    assert 1 not in cache
    with pytest.raises(KeyError):
        cache[1]


# Test 7: maxsize=1 edge case
def test_maxsize_one_with_ttl():
    """maxsize=1 should still respect TTL."""
    cache = make_cache(maxsize=1, ttl=1.0)
    cache[1] = 100
    
    assert len(cache) == 1
    assert 1 in cache
    
    cache.timer.freeze_at(1.0 + 0.0001)
    
    assert len(cache) == 1
    assert 1 not in cache


# Test 8: multiple items with different insertion times
def test_multiple_items_different_times():
    """Test behavior with items inserted at different times."""
    cache = make_cache(maxsize=3, ttl=1.0)
    
    cache.timer.freeze_at(0.0)
    cache[1] = 1
    
    cache.timer.freeze_at(0.5)
    cache[2] = 2
    
    cache.timer.freeze_at(0.9)
    cache[3] = 3
    
    # All items should be present
    assert len(cache) == 3
    
    # Now jump to after all expire
    cache.timer.freeze_at(1.0 + 0.0001)
    
    # Only item 3 should remain (inserted last, expires at 1.9)
    assert len(cache) == 1
    assert 3 in cache


# Test 9: popitem on empty cache raises proper error
def test_popitem_empty_cache_error_message():
    """popitem on empty cache should raise KeyError."""
    cache = make_cache(ttl=1.0)
    
    with pytest.raises(KeyError) as exc_info:
        cache.popitem()
    
    assert "TTLCache" in str(exc_info.value)


# Test 10: ttl property returns correct value
def test_ttl_property():
    """ttl property should return the configured TTL."""
    cache = make_cache(ttl=5.0)
    assert cache.ttl == 5.0
    
    cache = make_cache(ttl=math.inf)
    assert cache.ttl == math.inf


# Test 11: differential test - random operations vs reference model
@given(st.lists(st.integers(-100, 100), min_size=1, max_size=10))
def test_random_operations_consistency(data):
    """Random sequence of operations should produce consistent results."""
    from collections import OrderedDict
    
    ref_timer = FakeTimer(start=0)
    ref_data = OrderedDict()
    ref_expires = {}
    
    cache = make_cache(ttl=1.0, timer=ref_timer)
    
    for op in data:
        ref_timer.tick()
        current_time = ref_timer.value
        
        if op >= 0:
            # Set operation
            key = op
            val = op * 10
            
            # Reference model logic
            if key in ref_data:
                ref_data.move_to_end(key)
            else:
                if len(ref_data) >= 2:
                    oldest_key = next(iter(ref_data))
                    del ref_data[oldest_key]
                    del ref_expires[oldest_key]
            
            ref_data[key] = val
            ref_expires[key] = current_time + 1.0
            
            # Cache logic
            cache[key] = val
        else:
            # Get operation (negative numbers)
            key = abs(op)
            if key in ref_data:
                ref_data.move_to_end(key)
                
                # Check if expired
                if current_time < ref_expires[key]:
                    # Not expired
                    pass
                else:
                    # Expired - remove from reference
                    del ref_data[key]
                    del ref_expires[key]
                    if key in cache:
                        del cache[key]
            else:
                # Not in cache
                try:
                    cache[key]
                except KeyError:
                    pass
    
    # Verify consistency
    for key in ref_data:
        assert key in cache, f"Key {key} in ref but not in cache"
        assert cache[key] == ref_data[key], f"Value mismatch for key {key}"
    
    for key in cache:
        assert key in ref_data, f"Key {key} in cache but not in ref"


# Test 12: test_setdefault_respects_expiration properly
def test_setdefault_respects_expiration():
    """setdefault should respect TTL expiration."""
    cache = make_cache(ttl=1.0)
    cache[1] = 100
    
    # At expiry time
    cache.timer.freeze_at(1.0)
    
    # setdefault should not add a new default if key exists
    result = cache.setdefault(1, 999)
    assert result == 100
    assert 1 in cache
    
    # After expiry
    cache.timer.freeze_at(1.0 + 0.0001)
    
    # setdefault should add the default since key is expired
    result = cache.setdefault(1, 999)
    assert result == 999
    assert 1 in cache


# Test 13: test_pickle_roundtrip properly
def test_pickle_roundtrip():
    """Pickle roundtrip should preserve cache state."""
    original_timer = FakeTimer(start=0)
    cache = make_cache(maxsize=2, ttl=1.0, timer=original_timer)
    cache[1] = 100
    cache[2] = 200
    
    # Pickle and unpickle
    pickled = pickle.dumps(cache)
    restored = pickle.loads(pickled)
    
    # Check state is preserved
    assert len(restored) == 2
    assert 1 in restored
    assert 2 in restored
    assert restored[1] == 100
    assert restored[2] == 200


# Test 14: test_expire_consistency properly
def test_expire_consistency():
    """expire() should consistently return expired items."""
    cache = make_cache(maxsize=3, ttl=1.0)
    
    cache.timer.freeze_at(0.0)
    cache[1] = 1
    cache[2] = 2
    
    cache.timer.freeze_at(0.5)
    cache[3] = 3
    
    # Everything expires at t=1.0
    cache.timer.freeze_at(1.0)
    
    # First expire call
    expired1 = list(cache.expire())
    assert len(expired1) == 3
    
    # Second expire call should return nothing
    expired2 = list(cache.expire())
    assert len(expired2) == 0
    
    # Items should be gone
    assert len(cache) == 0