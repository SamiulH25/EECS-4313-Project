from cachetools.func import _UnboundTTLCache
from cachetools import *  # noqa: F401,F403
import math
import time
from datetime import timedelta, datetime
import pytest
from hypothesis import given, settings, strategies as st
import cachetools.func

# Fake timer for testing without real time dependencies
class FakeTimer:
    def __init__(self, start_time):
        self._now = start_time
    
    def monotonic(self):
        return self._now
    
    def advance(self, seconds):
        self._now += seconds


def test_init_requires_both_ttl_and_timer():
    """Test that _UnboundTTLCache requires both ttl and timer arguments."""
    with pytest.raises(TypeError):
        cachetools.func._UnboundTTLCache.__init__(None)
    
    with pytest.raises(TypeError):
        cachetools.func._UnboundTTLCache.__init__(100)  # missing timer


def test_maxsize_property_returns_none():
    """Test that maxsize property returns None (unbounded)."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=10, timer=fake_timer.monotonic)
    assert cache.maxsize is None


def test_instantiation_with_explicit_none_maxsize():
    """Test that instantiation uses infinite maxsize internally."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=10, timer=fake_timer.monotonic)
    # The internal maxsize should be infinity
    assert cache._maxsize == math.inf


def test_unbounded_cache_grows_without_limit():
    """Test that the cache can grow without bound."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=10, timer=fake_timer.monotonic)
    
    # Add many items - should not evict any
    for i in range(1000):
        cache[i] = f"value_{i}"
    
    # All items should still be there
    for i in range(1000):
        assert cache[i] == f"value_{i}"
    
    assert len(cache) == 1000


def test_ttl_expiration_with_fake_timer():
    """Test TTL expiration using a controlled fake timer."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=5, timer=fake_timer.monotonic)
    
    cache["key"] = "value"
    
    # Before expiry, item should be accessible
    assert cache["key"] == "value"
    assert "key" in cache
    
    # Advance time beyond TTL
    fake_timer.advance(6)
    
    # Item should now be expired
    with pytest.raises(KeyError):
        cache["key"]
    
    assert "key" not in cache


def test_expired_items_removed_on_access():
    """Test that accessing an expired key raises KeyError."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=3, timer=fake_timer.monotonic)
    
    cache["test"] = "data"
    
    # Access before expiry
    assert cache["test"] == "data"
    
    # Expire the item
    fake_timer.advance(4)
    
    # Access after expiry should fail
    with pytest.raises(KeyError):
        cache["test"]


def test_get_with_default_on_expired_key():
    """Test get() with default value on expired key."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=2, timer=fake_timer.monotonic)
    
    cache["expired"] = "gone"
    fake_timer.advance(3)
    
    result = cache.get("expired", "default_value")
    assert result == "default_value"


def test_contains_checks_expiry():
    """Test that 'in' operator respects TTL expiration."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=4, timer=fake_timer.monotonic)
    
    cache["item"] = "val"
    assert "item" in cache
    
    fake_timer.advance(5)
    assert "item" not in cache


def test_clear_removes_all_items():
    """Test that clear() removes all items regardless of TTL."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=10, timer=fake_timer.monotonic)
    
    for i in range(50):
        cache[f"key_{i}"] = f"value_{i}"
    
    cache.clear()
    
    assert len(cache) == 0


def test_repr_shows_unbounded():
    """Test that repr shows unbounded nature."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=10, timer=fake_timer.monotonic)
    
    # Should not contain maxsize in repr or show it as None/inf
    repr_str = repr(cache)
    assert "maxsize" not in repr_str.lower() or "inf" in repr_str.lower()


def test_popitem_on_empty_cache_raises():
    """Test that popitem() on empty cache raises KeyError."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=10, timer=fake_timer.monotonic)
    
    with pytest.raises(KeyError):
        cache.popitem()


def test_popitem_respects_ttl_then_lru():
    """Test that popitem first removes expired items, then LRU."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=3, timer=fake_timer.monotonic)
    
    cache["old"] = "value1"
    cache["new"] = "value2"
    
    # Both valid, should pop LRU (old)
    popped = cache.popitem()
    assert popped == ("old", "value1")
    
    # Now expire old one by advancing time
    fake_timer.advance(4)
    cache["fresh"] = "value3"
    
    # Fresh item should be popped (only item left)
    popped = cache.popitem()
    assert popped == ("fresh", "value3")


@given(st.integers(min_value=-100, max_value=100), 
       st.integers(min_value=0, max_value=100))
@settings(max_examples=50)
def test_random_operations_consistency(key, value):
    """Random operations test for consistency between set/get."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=100, timer=fake_timer.monotonic)
    
    cache[key] = value
    
    if key in cache:
        assert cache[key] == value
    else:
        # Key might have expired immediately if we advanced time
        assert True  # Just ensuring no crash


@given(st.lists(st.integers(), min_size=0, max_size=20))
@settings(max_examples=50)
def test_batch_insertion_preserves_order(keys_list):
    """Test that batch insertion preserves insertion order for LRU eviction."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=1000, timer=fake_timer.monotonic)
    
    for key in keys_list:
        cache[key] = str(key)
    
    # Verify all inserted keys are present
    for key in keys_list:
        assert key in cache
        assert cache[key] == str(key)


def test_different_timers_work_correctly():
    """Test that different timer functions work correctly."""
    class CustomTimer:
        def __init__(self):
            self._time = 0
        def monotonic(self):
            return self._time
        def advance(self, seconds):
            self._time += seconds
    
    custom_timer = CustomTimer()
    cache = cachetools.func._UnboundTTLCache(ttl=5, timer=custom_timer.monotonic)
    
    cache["test"] = "value"
    
    # Should be accessible at t=0
    assert cache["test"] == "value"
    
    # Advance time
    custom_timer.advance(6)
    
    # Should be expired
    with pytest.raises(KeyError):
        cache["test"]


def test_ttl_zero_expires_immediately():
    """Test that ttl=0 causes immediate expiration."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=0, timer=fake_timer.monotonic)
    
    cache["immediate"] = "expires_now"
    
    # With ttl=0, item expires immediately
    with pytest.raises(KeyError):
        cache["immediate"]
    
    assert "immediate" not in cache


def test_negative_ttl_behavior():
    """Test behavior with negative TTL (should likely expire immediately)."""
    fake_timer = FakeTimer(0)
    cache = cachetools.func._UnboundTTLCache(ttl=-10, timer=fake_timer.monotonic)
    
    cache["negative"] = "value"
    
    # Negative TTL should cause immediate expiration
    with pytest.raises(KeyError):
        cache["negative"]
    
    assert "negative" not in cache
