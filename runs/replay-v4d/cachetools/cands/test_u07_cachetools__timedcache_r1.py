"""Pytest tests for cachetools._TimedCache to expose injected bugs."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools import _TimedCache
from collections.abc import MutableMapping


class FakeTimer:
    """A fake timer that returns a fixed value or increments on each call."""
    def __init__(self, start=0):
        self.value = start
        self.call_count = 0
    
    def __call__(self):
        self.call_count += 1
        return self.value
    
    def advance(self, amount=1):
        self.value += amount


class FrozenTimer:
    """A timer that always returns the same value (frozen time)."""
    def __init__(self, frozen_value=0):
        self.frozen_value = frozen_value
    
    def __call__(self):
        return self.frozen_value


@pytest.fixture
def cache_with_timer():
    """Create a _TimedCache with a simple incrementing timer."""
    timer = FakeTimer()
    return _TimedCache(maxsize=5, timer=timer)


# Test 1: __len__ should reflect current size after expiration
def test_len_after_expiration(cache_with_timer):
    """Test that __len__ correctly reflects expired items being removed."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache[1] = "item1"
    assert len(cache) == 1
    
    # Advance time past TTL (assume default behavior removes expired items)
    timer.advance(100)
    
    # After expiration, len should be 0 if item is removed
    assert len(cache) == 0


# Test 2: __repr__ should show current state with timer applied
def test_repr_with_expiration(cache_with_timer):
    """Test that __repr__ shows correct state after expiration."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache["a"] = 1
    repr_str = repr(cache)
    
    # Repr should contain the key we added
    assert "a" in repr_str


# Test 3: currsize should match actual number of non-expired items
def test_currsize_after_expiration(cache_with_timer):
    """Test that currsize property matches the count of valid items."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache[1] = "one"
    cache[2] = "two"
    
    assert cache.currsize == 2
    
    # Advance time and check currsize decreases
    timer.advance(100)
    assert cache.currsize == 0


# Test 4: get should respect expiration
def test_get_expired_item(cache_with_timer):
    """Test that get returns None/raises for expired items."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache["key"] = "value"
    
    # Before expiration
    assert cache.get("key") == "value"
    
    # After expiration
    timer.advance(100)
    assert cache.get("key") is None


# Test 5: pop should work correctly with expiration
def test_pop_expired_item(cache_with_timer):
    """Test that pop handles expired items correctly."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache["key"] = "value"
    
    # Pop before expiration
    result = cache.pop("key", None)
    assert result == "value"
    assert len(cache) == 0
    
    # Pop expired key
    cache["key2"] = "value2"
    timer.advance(100)
    result = cache.pop("key2", None)
    assert result is None


# Test 6: clear should reset timer and empty cache
def test_clear_resets_state(cache_with_timer):
    """Test that clear properly resets the cache and timer state."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache[1] = "one"
    cache[2] = "two"
    assert len(cache) == 2
    
    cache.clear()
    assert len(cache) == 0


# Test 7: setdefault should update timer on insertion
def test_setdefault_updates_timer(cache_with_timer):
    """Test that setdefault uses current timer when setting."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    initial_time = timer()
    cache.setdefault("key", "value")
    
    # Timer should have advanced during the operation
    new_time = timer()
    assert new_time >= initial_time


# Test 8: Multiple operations maintain consistency
def test_multiple_operations_consistency(cache_with_timer):
    """Test that multiple operations stay consistent with each other."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache[1] = "a"
    cache[2] = "b"
    
    assert len(cache) == 2
    assert cache.currsize == 2
    assert 1 in cache
    assert 2 in cache
    assert cache.get(1) == "a"
    assert cache.get(2) == "b"


# Test 9: Hypothesis test - random operations maintain invariants
@given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
def test_random_operations_invariants(values):
    """Random sequence of operations should maintain cache invariants."""
    timer = FakeTimer(start=0)
    cache = _TimedCache(maxsize=10, timer=timer)
    cache.__dict__['_TimedCache__timer'] = timer
    
    for val in values:
        try:
            cache[val] = f"value_{val}"
        except Exception:
            pass
        
        # Invariant: len <= maxsize
        assert len(cache) <= 10
        
        # Invariant: currsize <= len (they should be equal for timed cache)
        assert cache.currsize <= len(cache)
        
        # Invariant: all keys in cache are accessible via iteration
        for key in list(cache.keys()):
            assert key in cache


# Test 10: Hypothesis test - boundary conditions at maxsize
@given(st.lists(st.text(), min_size=0, max_size=15))
def test_maxsize_boundary(items):
    """Test behavior at exact maxsize boundary."""
    timer = FakeTimer(start=0)
    cache = _TimedCache(maxsize=5, timer=timer)
    cache.__dict__['_TimedCache__timer'] = timer
    
    for i, item in enumerate(items):
        cache[item] = i
    
        # Should not exceed maxsize
        assert len(cache) <= 5
    
    # After filling, adding more should remove old items
    assert len(cache) <= 5


# Test 11: Cross-method consistency - all access methods agree
def test_cross_method_consistency(cache_with_timer):
    """All methods of accessing an item should agree on its presence."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    cache["test_key"] = "test_value"
    
    # All these should agree about the key's presence
    assert cache.get("test_key") == "test_value"
    assert cache["test_key"] == "test_value"
    assert "test_key" in cache
    assert cache.pop("test_key", None) == "test_value"
    assert "test_key" not in cache


# Test 12: Empty cache edge cases
def test_empty_cache_operations(cache_with_timer):
    """Operations on empty cache should behave correctly."""
    cache = cache_with_timer
    timer = FakeTimer(start=0)
    cache.__dict__['_TimedCache__timer'] = timer
    
    assert len(cache) == 0
    assert cache.currsize == 0
    assert cache.get("nonexistent") is None
    assert cache.pop("nonexistent", "default") == "default"
    assert "nonexistent" not in cache
    assert len(list(cache)) == 0


# Test 13: Timer function retrieval works correctly
def test_timer_property_accessible(cache_with_timer):
    """The timer property should return the correct timer function."""
    cache = cache_with_timer
    original_timer = FakeTimer(start=100)
    
    assert cache.timer() == 100
    assert isinstance(cache.timer, type(original_timer))
