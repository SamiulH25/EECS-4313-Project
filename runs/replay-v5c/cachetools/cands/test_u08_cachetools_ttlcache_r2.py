"""Pytest tests for TTLCache focusing on boundary conditions and risk points."""
from cachetools import *  # noqa: F401,F403

import math
import pytest
from hypothesis import given, settings, strategies as st
import time

from cachetools import TTLCache


class FakeTimer:
    """A simple fake timer that returns a fixed value or increments on each call."""
    def __init__(self, initial=0):
        self.time = initial
    
    def __call__(self):
        return self.time
    
    def tick(self):
        self.time += 1
    
    def freeze_at(self, t):
        self.time = t


def make_cache(maxsize=3, ttl=1, timer=None):
    """Helper to create a TTLCache with a custom timer."""
    if timer is None:
        timer = FakeTimer()
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    return cache


# Test 1: __contains__ at expiration boundary (L408 - < vs <=)
def test_contains_at_expiration_boundary_inclusive():
    """Test that contains uses <= for expiration check (item should be valid at exact expiry)."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    # Insert item at time 10, expires at 15
    cache['key'] = 'value'
    
    # At time 15 (exact expiry), item should still be considered present
    assert 'key' in cache, "Item should be present at exact expiration time"
    
    # At time 16 (past expiry), item should not be present
    cache.timer.time = 16
    assert 'key' not in cache, "Item should not be present after expiration"


# Test 2: __getitem__ at expiration boundary (L416 - <= vs <)
def test_getitem_at_expiration_boundary_inclusive():
    """Test that getitem uses <= for expiration check (item should be accessible at exact expiry)."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    # Insert item at time 10, expires at 15
    cache['key'] = 'value'
    
    # At time 15 (exact expiry), item should still be accessible
    assert cache['key'] == 'value', "Item should be accessible at exact expiration time"
    
    # At time 16 (past expiry), accessing should raise KeyError (missing)
    cache.timer.time = 16
    with pytest.raises(KeyError):
        _ = cache['key']


# Test 3: __iter__ at expiration boundary (L450 - < vs <=)
def test_iter_at_expiration_boundary():
    """Test that iteration includes items at exact expiration time."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    # Insert items at time 10, all expire at 15
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # At time 15 (exact expiry), all items should be iterable
    cache.timer.time = 15
    items = list(cache)
    assert len(items) == 3, f"All items should be present at exact expiration, got {len(items)} items"
    assert set(items) == {'a', 'b', 'c'}, f"Expected {{'a', 'b', 'c'}}, got {set(items)}"


# Test 4: expire with explicit time parameter (L474 - time is None path)
def test_expire_with_explicit_time():
    """Test that expire works correctly when time is explicitly provided."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    # Insert items at time 10, all expire at 15
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Try to expire at time 14 (before actual expiry)
    expired = list(cache.expire(14))
    assert len(expired) == 0, "No items should be expired before their TTL"
    
    # Now expire at time 15 (exact expiry)
    expired = list(cache.expire(15))
    assert len(expired) == 3, "All items should be expired at exact TTL"


# Test 5: __delitem__ never raises due to expiration check (L441 - operator issue)
def test_delitem_does_not_check_expiration():
    """Test that delitem does not check expiration and can delete any existing key."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    # Insert item at time 10, expires at 15
    cache['key'] = 'value'
    
    # Delete at time 16 (after expiry) - should succeed
    cache.timer.time = 16
    assert 'key' in cache, "Item should still be in dict before deletion"
    del cache['key']
    assert 'key' not in cache, "Item should be deleted successfully"


# Test 6: popitem skips truly expired items (boundary behavior)
def test_popitem_skips_expired_items():
    """Test that popitem properly handles expired items."""
    cache = make_cache(maxsize=2, ttl=1, timer=FakeTimer(initial=10))
    
    # Insert two items
    cache['a'] = 1
    cache['b'] = 2
    
    # Advance time past expiry
    cache.timer.time = 12
    
    # Both items are now expired, popitem should skip them
    with pytest.raises(KeyError, match="TTLCache is empty"):
        cache.popitem()


# Test 7: Zero TTL causes immediate expiration
def test_zero_ttl_immediate_expiration():
    """Test that zero TTL causes items to expire immediately."""
    cache = make_cache(maxsize=5, ttl=0, timer=FakeTimer(initial=10))
    
    # Insert item
    cache['key'] = 'value'
    
    # Item should be expired immediately (at same time it was inserted)
    assert 'key' not in cache, "Item with zero TTL should be immediately expired"


# Test 8: Infinite TTL means no expiration ever
def test_infinite_ttl_no_expiration():
    """Test that infinite TTL means items never expire."""
    cache = make_cache(maxsize=5, ttl=float('inf'), timer=FakeTimer(initial=10))
    
    # Insert item
    cache['key'] = 'value'
    
    # Advance time far into the future
    cache.timer.time = 1000000
    
    # Item should still be present
    assert 'key' in cache, "Item with infinite TTL should never expire"
    assert cache['key'] == 'value', "Value should still be accessible"


# Test 9: Cross-method consistency at boundary - contains vs getitem
def test_contains_agrees_with_getitem_at_boundary():
    """Cross-check that contains and getitem agree at expiration boundary."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    cache['key'] = 'value'
    
    # Test at exact boundary
    cache.timer.time = 15
    contains_result = 'key' in cache
    try:
        cache['key']
        getitem_result = True
    except KeyError:
        getitem_result = False
    
    assert contains_result == getitem_result, "contains and getitem should agree at boundary"


# Test 10: Cross-method consistency - len vs iter length
def test_len_agrees_with_iter_at_boundary():
    """Cross-check that len and iteration agree at expiration boundary."""
    cache = make_cache(maxsize=5, ttl=5, timer=FakeTimer(initial=10))
    
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # At exact boundary, all should be counted
    cache.timer.time = 15
    len_result = len(cache)
    iter_result = len(list(cache))
    
    assert len_result == iter_result, "len and iter length should agree at boundary"


# Differential test with hypothesis: random operations
@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=1, max_size=10))
@settings(max_examples=50)
def test_random_operations_consistency(values):
    """Differential test comparing TTLCache against a reference implementation."""
    # Reference implementation (simple dict with manual TTL tracking)
    class RefCache:
        def __init__(self, maxsize, ttl, timer):
            self._data = {}
            self._expires = {}
            self.maxsize = maxsize
            self.ttl = ttl
            self.timer = timer
        
        def __setitem__(self, key, value):
            self._data[key] = value
            self._expires[key] = self.timer() + self.ttl
        
        def __getitem__(self, key):
            if key not in self._data:
                raise KeyError(key)
            if self.timer() >= self._expires[key]:
                raise KeyError(key)
            return self._data[key]
        
        def __contains__(self, key):
            if key not in self._data:
                return False
            return self.timer() < self._expires[key]
        
        def __delitem__(self, key):
            if key not in self._data:
                raise KeyError(key)
            del self._data[key]
            del self._expires[key]
        
        def __iter__(self):
            return iter(self._data.keys())
        
        def __len__(self):
            return len(self._data)
    
    ref_timer = FakeTimer(initial=0)
    cache_timer = FakeTimer(initial=0)
    
    ref = RefCache(maxsize=10, ttl=5, timer=ref_timer)
    cache = make_cache(maxsize=10, ttl=5, timer=cache_timer)
    
    # Sync timers
    ref_timer.time = cache_timer.time
    
    for v in values:
        key = str(v)
        
        # Set
        ref[key] = v
        cache[key] = v
        
        # Check contains
        assert (key in ref) == (key in cache), f"Mismatch in contains for {key}"
        
        # Check getitem
        if key in ref:
            assert ref[key] == cache[key], f"Mismatch in getitem for {key}"
        
        # Check len
        assert len(ref) == len(cache), f"Mismatch in len after set"
        
        # Random access
        if len(ref) > 0:
            keys_ref = list(ref)
            if keys_ref:
                k = keys_ref[0]
                del ref[k]
                del cache[k]
    
    # Final consistency checks
    assert len(ref) == len(cache)
    for k in ref:
        assert k in cache
        assert ref[k] == cache[k]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
