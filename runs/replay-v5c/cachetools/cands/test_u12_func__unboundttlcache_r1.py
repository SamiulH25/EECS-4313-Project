from cachetools import *  # noqa: F401,F403
import math
from cachetools.func import _UnboundTTLCache


class FakeTimer:
    """A fake timer that returns a fixed value."""
    def __init__(self, start_time):
        self.current_time = start_time

    def __call__(self):
        return self.current_time


def test_maxsize_returns_none():
    """Test that maxsize property returns None as documented."""
    cache = _UnboundTTLCache(ttl=60, timer=lambda: 0)
    assert cache.maxsize is None


def test_maxsize_is_not_a_constant():
    """Test that maxsize is not a constant (None), allowing unlimited growth."""
    cache = _UnboundTTLCache(ttl=60, timer=lambda: 0)
    # Should be able to add items without hitting a size limit
    for i in range(100):
        cache[f"key{i}"] = f"value{i}"
    assert len(cache) == 100


def test_cache_grows_unbounded_with_same_key_updates():
    """Test that updates to the same key don't increase currsize."""
    cache = _UnboundTTLCache(ttl=60, timer=lambda: 0)
    cache["key"] = "value1"
    assert cache.currsize == 1
    cache["key"] = "value2"
    assert cache.currsize == 1


def test_ttl_still_works_with_unbounded_cache():
    """Test that TTL expiration still works even with unbounded cache."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.__call__)
    
    cache["key"] = "value"
    assert "key" in cache
    
    timer.current_time = 4
    assert "key" in cache
    
    timer.current_time = 5
    try:
        _ = cache["key"]
        assert False, "Key should have expired"
    except KeyError:
        pass
    
    assert "key" not in cache


def test_mixed_operations_with_fake_timer():
    """Test mixed operations with a fake timer."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(ttl=10, timer=timer.__call__)
    
    # Add some items
    cache["a"] = "a_value"
    cache["b"] = "b_value"
    assert len(cache) == 2
    assert cache.currsize == 2
    
    # Advance time past TTL
    timer.current_time = 15
    
    # Try to access - should raise KeyError due to expiration
    try:
        _ = cache["a"]
        assert False, "Key 'a' should have expired"
    except KeyError:
        pass
    
    # New items can still be added
    cache["c"] = "c_value"
    assert len(cache) == 3
    assert cache.currsize == 3


def test_empty_cache_has_zero_currsize():
    """Test that an empty cache has currsize of 0."""
    cache = _UnboundTTLCache(ttl=60, timer=lambda: 0)
    assert cache.currsize == 0


def test_contains_and_getitem_consistency_at_boundary():
    """Test that k in c agrees with c[k] at expiry boundary."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.__call__)
    
    cache["key"] = "value"
    
    # At exactly TTL, item should still exist
    timer.current_time = 5
    assert ("key" in cache) == True
    
    # Just after TTL, item should not exist
    timer.current_time = 5.0001
    assert ("key" in cache) == False


def test_clear_resets_cache_state():
    """Test that clear removes all items."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(ttl=60, timer=timer.__call__)
    
    cache["a"] = "a_value"
    cache["b"] = "b_value"
    assert len(cache) == 2
    
    cache.clear()
    assert len(cache) == 0
    assert cache.currsize == 0


def test_multiple_keys_expiration_independence():
    """Test that expiration of one key doesn't affect others."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.__call__)
    
    cache["a"] = "a_value"
    cache["b"] = "b_value"
    
    timer.current_time = 6
    
    # Both should be expired
    try:
        _ = cache["a"]
        assert False, "Key 'a' should have expired"
    except KeyError:
        pass
    
    try:
        _ = cache["b"]
        assert False, "Key 'b' should have expired"
    except KeyError:
        pass
    
    assert "a" not in cache
    assert "b" not in cache


def test_unbound_cache_allows_many_items():
    """Test that unbound cache can hold many items without eviction."""
    cache = _UnboundTTLCache(ttl=60, timer=lambda: 0)
    
    # Add many items
    for i in range(1000):
        cache[f"key{i}"] = f"value{i}"
    
    assert len(cache) == 1000
    assert cache.currsize == 1000
    
    # Verify we can still access them
    for i in range(1000):
        assert cache[f"key{i}"] == f"value{i}"


def test_timer_function_called_correctly():
    """Test that the timer function is used for expiration calculations."""
    call_count = [0]
    
    class CounterTimer:
        def __init__(self):
            self.time = 0
        
        def __call__(self):
            call_count[0] += 1
            return self.time
    
    timer = CounterTimer()
    cache = _UnboundTTLCache(ttl=10, timer=timer)
    
    cache["key"] = "value"
    
    # Access timer multiple times
    timer.time = 5
    _ = cache.get("key", default="default")
    
    timer.time = 15
    try:
        _ = cache["key"]
        assert False
    except KeyError:
        pass
    
    # Timer should have been called at least once
    assert call_count[0] >= 1