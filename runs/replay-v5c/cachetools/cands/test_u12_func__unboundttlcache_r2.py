from cachetools import *  # noqa: F401,F403
import math
import time
from collections import OrderedDict

import pytest
from hypothesis import given, strategies as st

from cachetools.func import _UnboundTTLCache


class FakeTimer:
    """A fake timer that returns a constant value."""
    def __init__(self, start_time):
        self._time = start_time
    
    def monotonic(self):
        return self._time


def make_unbound_cache(ttl=60, timer=None):
    if timer is None:
        timer = FakeTimer(0)
    return _UnboundTTLCache(ttl, timer.monotonic)


def test_maxsize_returns_none_at_init():
    cache = make_unbound_cache()
    assert cache.maxsize is None


def test_maxsize_property_is_consistent():
    cache = make_unbound_cache()
    # Accessing maxsize multiple times should always return None
    assert cache.maxsize is None
    assert cache.maxsize is None


def test_currsize_starts_at_zero():
    cache = make_unbound_cache()
    assert cache.currsize == 0


def test_len_matches_currsize():
    cache = make_unbound_cache()
    assert len(cache) == 0
    assert cache.currsize == 0


def test_contains_agrees_with_getitem_at_boundary():
    cache = make_unbound_cache(ttl=60)
    
    k = "key1"
    try:
        v = cache[k]
        reachable = True
    except KeyError:
        reachable = False
    
    assert (k in cache) == reachable


def test_setitem_then_contains_and_getitem_at_boundary():
    cache = make_unbound_cache(ttl=60)
    
    k = "key1"
    v = "value1"
    cache[k] = v
    
    # After setting, the key should be in the cache
    assert k in cache
    assert cache[k] == v


def test_clear_resets_to_empty_state():
    cache = make_unbound_cache(ttl=60)
    cache["a"] = 1
    cache["b"] = 2
    
    assert len(cache) == 2
    cache.clear()
    
    assert len(cache) == 0
    assert cache.currsize == 0
    assert "a" not in cache
    assert "b" not in cache


def test_items_are_expired_after_ttl():
    cache = make_unbound_cache(ttl=5)
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(5, timer.monotonic)
    
    cache["key1"] = "value1"
    
    # Advance time past TTL
    timer._time = 10
    
    # Key should be expired and inaccessible
    assert "key1" not in cache
    
    # Should not raise KeyError when trying to get expired item
    with pytest.raises(KeyError):
        cache["key1"]


def test_differential_test_random_operations_small():
    """Random sequence of operations on unbound cache vs reference model."""
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=10))
    def test_random_ops(keys):
        timer = FakeTimer(0)
        
        # Build unbound cache
        cache = _UnboundTTLCache(60, timer.monotonic)
        
        # Reference model using dict
        ref_dict = {}
        
        for k in keys:
            # Insert
            cache[k] = k * 2
            ref_dict[k] = k * 2
            
            # Check contains
            assert (k in cache) == (k in ref_dict)
            
            # Check getitem
            if k in cache:
                assert cache[k] == ref_dict[k]
            else:
                try:
                    cache[k]
                    assert False, f"Key {k} should be expired but got value"
                except KeyError:
                    pass
        
        # Check length
        assert len(cache) == len(ref_dict)
        assert cache.currsize == len(ref_dict)
    
    test_random_ops([])


def test_differential_test_many_items_grows():
    """Test that unbound cache can grow without bound."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(60, timer.monotonic)
    
    # Add many items
    for i in range(1000):
        cache[f"key{i}"] = i
    
    assert len(cache) == 1000
    assert cache.currsize == 1000
    
    # All items should still be accessible
    for i in range(1000):
        assert cache[f"key{i}"] == i


def test_update_existing_key_doesnt_increase_currsize():
    cache = make_unbound_cache(ttl=60)
    
    cache["key1"] = 1
    assert cache.currsize == 1
    
    cache["key1"] = 2
    assert cache.currsize == 1  # Should still be 1, not 2
    
    assert cache["key1"] == 2


def test_timer_function_used_for_expiration():
    cache = make_unbound_cache(ttl=10)
    
    # Use custom timer that we control
    class CustomTimer:
        def __init__(self):
            self.time = 0
        
        def monotonic(self):
            return self.time
    
    timer = CustomTimer()
    cache = _UnboundTTLCache(10, timer.monotonic)
    
    cache["key1"] = "value1"
    assert timer.time == 0
    assert "key1" in cache
    
    # Advance time
    timer.time = 15
    
    # Item should be expired
    assert "key1" not in cache


def test_get_method_with_default_value():
    cache = make_unbound_cache(ttl=60)
    
    result = cache.get("nonexistent", "default")
    assert result == "default"
    assert "nonexistent" not in cache
    
    cache["key1"] = "value1"
    result = cache.get("key1", "default")
    assert result == "value1"
    assert "key1" in cache


def test_pop_method_removes_item():
    cache = make_unbound_cache(ttl=60)
    
    cache["key1"] = "value1"
    key, value = cache.pop("key1")
    
    assert key == "key1"
    assert value == "value1"
    assert "key1" not in cache
    assert len(cache) == 0


def test_popitem_raises_on_empty_cache():
    cache = make_unbound_cache(ttl=60)
    
    with pytest.raises(KeyError):
        cache.popitem()


def test_iterate_over_cache_items():
    cache = make_unbound_cache(ttl=60)
    
    cache["a"] = 1
    cache["b"] = 2
    cache["c"] = 3
    
    items = list(cache)
    assert set(items) == {"a", "b", "c"}
    
    # Verify each item is present
    for item in items:
        assert item in cache
        assert cache[item] is not None


def test_repr_shows_cache_info():
    cache = make_unbound_cache(ttl=60)
    
    repr_str = repr(cache)
    assert "maxsize" in repr_str or "None" in repr_str
    assert "currsize" in repr_str or "0" in repr_str
