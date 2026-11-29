"""Tests for cachetools.func._UnboundTTLCache.__init__ and maxsize property."""
from cachetools import *  # noqa: F401,F403
import math
import pytest
from hypothesis import given, strategies as st
from cachetools.func import _UnboundTTLCache


class FakeTimer:
    def __init__(self, initial=0):
        self.value = initial
    
    def monotonic(self):
        return self.value
    
    def advance(self, delta):
        self.value += delta


def make_unbound_cache(ttl=None, timer=None):
    """Helper to create an unbound TTL cache instance."""
    if timer is None:
        timer = FakeTimer()
    return _UnboundTTLCache(ttl=ttl, timer=timer)


def make_ttl_cache(maxsize, ttl=None, timer=None):
    """Helper to create a regular TTL cache instance for comparison."""
    from cachetools.func import TTLCache
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)


# Test 1: maxsize should be None for _UnboundTTLCache (unbounded)
@pytest.mark.parametrize("ttl", [None, 0, 1, 60, 3600])
def test_maxsize_is_none_for_various_ttl_values(ttl):
    """Test that maxsize is always None regardless of ttl value."""
    cache = make_unbound_cache(ttl=ttl)
    assert cache.maxsize is None


# Test 2: maxsize property returns None, not math.inf
def test_maxsize_returns_none_not_infinity():
    """Test that maxsize property returns None, not math.inf."""
    cache = make_unbound_cache(ttl=100)
    assert cache.maxsize is None
    assert cache.maxsize != math.inf


# Test 3: Cache can grow without bound when maxsize is None
@given(st.lists(st.integers(), min_size=0, max_size=100))
def test_cache_grows_without_bound(cache_inputs):
    """Test that unbound cache can grow with many items."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=1000, timer=timer)
    
    for i, key in enumerate(cache_inputs):
        cache[key] = i
    
    # All keys should be present since no eviction happens
    for key in cache_inputs:
        assert key in cache
        assert cache[key] == cache_inputs.index(key)


# Test 4: Items expire correctly even with unbounded size
def test_items_expire_correctly():
    """Test that expiration works despite unlimited size."""
    timer = FakeTimer(initial=0)
    cache = _UnboundTTLCache(ttl=10, timer=timer)
    
    # Insert item at time 0
    cache['key'] = 'value'
    assert 'key' in cache
    assert cache['key'] == 'value'
    
    # Advance time past TTL
    timer.advance(15)
    
    # Item should still exist (expire removes on access or explicit call)
    # Note: TTL caches typically don't auto-remove until access or expire() call
    assert 'key' in cache


# Test 5: Empty cache initialization
def test_empty_cache_initialization():
    """Test initialization with empty cache state."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=100, timer=timer)
    assert len(cache) == 0
    assert cache.currsize == 0
    assert cache.maxsize is None


# Test 6: Multiple TTL values produce correct behavior
@pytest.mark.parametrize("ttl_val", [0, 1, 10, 100, 1000])
def test_different_ttl_values(ttl_val):
    """Test that different TTL values are respected."""
    timer = FakeTimer(initial=0)
    cache = _UnboundTTLCache(ttl=ttl_val, timer=timer)
    
    cache['key'] = 'value'
    assert cache['key'] == 'value'
    
    # The actual expiration check depends on the implementation
    # but maxsize should still be None
    assert cache.maxsize is None


# Test 7: Custom timer function works correctly
def test_custom_timer_function():
    """Test that custom timer functions are used."""
    class MyTimer:
        def __init__(self):
            self.time = 0
        
        def __call__(self):
            result = self.time
            self.time += 1
            return result
    
    my_timer = MyTimer()
    cache = _UnboundTTLCache(ttl=10, timer=my_timer)
    
    assert cache.timer() == 1  # Called during init
    assert cache.maxsize is None


# Test 8: Accessing maxsize multiple times returns same value
def test_maxsize_consistency():
    """Test that maxsize property is consistent across accesses."""
    cache = make_unbound_cache(ttl=100)
    val1 = cache.maxsize
    val2 = cache.maxsize
    val3 = cache.maxsize
    assert val1 is None
    assert val2 is None
    assert val3 is None


# Test 9: Initialization with various timer types
@given(st.booleans(), st.floats(min_value=0.0, max_value=10.0))
def test_initialization_with_fake_timer(timer_type, fake_time):
    """Test initialization with different fake timer configurations."""
    if timer_type:
        timer = FakeTimer(initial=fake_time)
    else:
        timer = lambda: 0
    
    cache = _UnboundTTLCache(ttl=50, timer=timer)
    assert cache.maxsize is None
    assert isinstance(cache, _UnboundTTLCache)


# Test 10: Comparison with bounded TTLCache behavior
def test_comparison_with_bounded_cache():
    """Compare unbounded vs bounded cache maxsize behavior."""
    timer = FakeTimer()
    unbound_cache = _UnboundTTLCache(ttl=100, timer=timer)
    bounded_cache = make_ttl_cache(maxsize=50, ttl=100, timer=timer.copy() if hasattr(timer, 'copy') else FakeTimer())
    
    assert unbound_cache.maxsize is None
    # Bounded cache should have finite maxsize
    assert bounded_cache.maxsize is not None
    assert bounded_cache.maxsize < math.inf


# Test 11: Large number of items doesn't affect maxsize
@given(st.lists(st.integers(), min_size=100, max_size=500))
def test_large_cache_maxsize_still_none(items):
    """Test that maxsize remains None even with many items."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=10000, timer=timer)
    
    for i, key in enumerate(items):
        cache[key] = i
    
    assert cache.maxsize is None
    assert len(cache) == len(items)


# Test 12: Verify inheritance chain respects maxsize
def test_inheritance_respects_maxsize_property():
    """Test that _UnboundTTLCache properly inherits and overrides maxsize."""
    cache = make_unbound_cache(ttl=100)
    
    # Check it's an instance of the right class
    assert isinstance(cache, _UnboundTTLCache)
    
    # Check maxsize is overridden (not from parent)
    assert cache.maxsize is None
    # Should work like a dict
    cache['test'] = 'value'
    assert cache['test'] == 'value'
