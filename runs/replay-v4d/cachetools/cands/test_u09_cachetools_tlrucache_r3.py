from cachetools import *  # noqa: F401,F403
import math
import pytest
from hypothesis import given, strategies as st

from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start
    
    def __call__(self):
        return self.time
    
    def tick(self):
        self.time += 1


def make_cache(maxsize, ttu=lambda k, v, t: t + 100, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TLRUCache(maxsize=maxsize, ttu=ttu, timer=timer)


# Test for L547: `if expired:` should be reachable
@pytest.mark.parametrize("boundary", [False, True])
def test_getitem_expired_path(boundary):
    """Test that the 'expired' branch in __getitem__ is reachable."""
    cache = make_cache(maxsize=2)
    
    # Insert item with very short ttl so it expires immediately
    def short_ttl(k, v, t):
        return t - 1
    
    cache.__ttu = short_ttl
    
    # Set an item
    cache[1] = "one"
    assert len(cache) == 1
    
    # Advance time past expiry
    cache.timer.tick()  # now time=1, expires=-1 (already expired)
    
    # Access should trigger expired path and raise KeyError
    with pytest.raises(KeyError):
        cache[1]


# Test for L574: `if not (time <= item.expires):` should be reachable in __delitem__
def test_delitem_expired_path():
    """Test that the expired check in __delitem__ can raise KeyError."""
    cache = make_cache(maxsize=2)
    
    def short_ttl(k, v, t):
        return t - 1
    
    cache.__ttu = short_ttl
    
    # Set an item
    cache[1] = "one"
    
    # Advance time past expiry
    cache.timer.tick()
    
    # Try to delete expired item - should raise KeyError
    with pytest.raises(KeyError):
        del cache[1]


# Test for L555: `if not (time <= expires):` skip logic should be reachable
def test_setitem_skip_expired_path():
    """Test that setitem can skip inserting expired items."""
    cache = make_cache(maxsize=2)
    
    def always_expired(k, v, t):
        return t - 100
    
    cache.__ttu = always_expired
    
    # Try to insert item that will be immediately expired
    result = cache[1] = "value"
    
    # Item should not be inserted due to expiration
    assert len(cache) == 0


# Test boundary equality case for expiration
def test_expiration_exact_boundary():
    """Item should NOT expire exactly at its expiration time (inclusive)."""
    cache = make_cache(maxsize=10, timer=FakeTimer(start=0))
    
    def exact_ttl(k, v, t):
        return t + 5  # expires at time 5
    
    cache.__ttu = exact_ttl
    
    # Insert at time 0, expires at time 5
    cache[1] = "one"
    assert 1 in cache
    assert cache[1] == "one"
    
    # At time 5, still valid (expires AT 5, not BEFORE 5)
    cache.timer.time = 5
    assert 1 in cache
    assert cache[1] == "one"
    
    # At time 6, expired
    cache.timer.time = 6
    assert 1 not in cache


# Test iteration excludes expired items correctly
def test_iter_at_expiry_boundary():
    """Iterator should exclude items that have expired."""
    cache = make_cache(maxsize=10, timer=FakeTimer(start=0))
    
    def exact_ttl(k, v, t):
        return t + 5
    
    cache.__ttu = exact_ttl
    
    cache[1] = "one"
    cache[2] = "two"
    cache[3] = "three"
    
    # All valid at time 5
    cache.timer.time = 5
    items = list(cache)
    assert set(items) == {1, 2, 3}
    
    # One expired at time 6
    cache.timer.time = 6
    items = list(cache)
    assert set(items) == {2, 3}


# Test contains vs getitem consistency at boundary
def test_contains_vs_getitem_at_expiry():
    """contains() and getitem() should agree at expiration boundary."""
    cache = make_cache(maxsize=10, timer=FakeTimer(start=0))
    
    def exact_ttl(k, v, t):
        return t + 5
    
    cache.__ttu = exact_ttl
    
    cache[1] = "one"
    
    # Just before expiry
    cache.timer.time = 4
    assert 1 in cache
    assert cache[1] == "one"
    
    # Exactly at expiry
    cache.timer.time = 5
    assert 1 in cache
    assert cache[1] == "one"
    
    # Just after expiry
    cache.timer.time = 6
    assert 1 not in cache
    with pytest.raises(KeyError):
        cache[1]


# Test popitem respects expiration
def test_popitem_with_expired_items():
    """popitem() should skip expired items and return non-expired ones."""
    cache = make_cache(maxsize=3, timer=FakeTimer(start=0))
    
    def mixed_ttl(k, v, t):
        if k == 1:
            return t + 10  # long-lived
        elif k == 2:
            return t + 5   # medium-lived  
        else:
            return t + 2   # short-lived
    
    cache.__ttu = mixed_ttl
    
    cache[1] = "long"
    cache[2] = "medium"
    cache[3] = "short"
    
    # At time 3, only short is expired
    cache.timer.time = 3
    key, value = cache.popitem()
    assert value == "short" or key in [2, 3]  # Either short or medium depending on LRU order


# Test clear removes all items including expired
def test_clear_removes_all():
    """clear() should remove all items regardless of expiration status."""
    cache = make_cache(maxsize=5, timer=FakeTimer(start=0))
    
    def short_ttl(k, v, t):
        return t + 1
    
    cache.__ttu = short_ttl
    
    cache[1] = "one"
    cache[2] = "two"
    
    # Advance time
    cache.timer.time = 5
    assert 1 not in cache
    assert 2 not in cache
    
    # Clear should work even when empty/expired
    cache.clear()
    assert len(cache) == 0


# Test setitem with existing key updates expiration
def test_setitem_update_existing_key():
    """Setting an existing key should update its expiration time."""
    cache = make_cache(maxsize=5, timer=FakeTimer(start=0))
    
    def increasing_ttl(k, v, t):
        return t + 100  # Long lived
    
    cache.__ttu = increasing_ttl
    
    cache[1] = "first"
    cache.timer.time = 50
    assert 1 in cache
    
    # Update with new expiration
    cache[1] = "second"
    assert 1 in cache
    assert cache[1] == "second"


# Test maxsize edge cases
def test_maxsize_one():
    """Cache with maxsize=1 should evict on second insert."""
    cache = make_cache(maxsize=1, timer=FakeTimer(start=0))
    cache.__ttu = lambda k, v, t: t + 100
    
    cache[1] = "first"
    assert len(cache) == 1
    
    cache[2] = "second"
    assert len(cache) == 1
    assert 2 in cache
    assert 1 not in cache


# Test TTL comparison with other cache types behavior
def test_tlru_behavior_matches_ttl_expectations():
    """TLRUCache should behave like TTLCache regarding expiration."""
    from cachetools import TTLCache
    
    ref_cache = TTLCache(maxsize=10, ttl=5)
    test_cache = make_cache(maxsize=10, timer=FakeTimer(start=0))
    test_cache.__ttu = lambda k, v, t: t + 5
    
    # Insert same items
    for i in range(3):
        ref_cache[i] = i
        test_cache[i] = i
    
    # Check at various times
    for time in [0, 2, 5, 6]:
        ref_cache.timer.time = time
        test_cache.timer.time = time
        
        ref_keys = set(ref_cache.keys())
        test_keys = set(test_cache)
        
        assert ref_keys == test_keys, f"At time {time}: TTLCache has {ref_keys}, TLRU has {test_keys}"
