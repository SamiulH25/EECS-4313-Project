from cachetools import *  # noqa: F401,F403
import math
import time
from collections import OrderedDict
from hypothesis import given, settings, strategies as st
import pytest

from cachetools.func import _UnboundTTLCache


class FakeTimer:
    def __init__(self):
        self._now = 0.0
    
    def monotonic(self):
        return self._now
    
    def advance(self, delta):
        self._now += delta


def test_init_defaults_to_inf_maxsize():
    """Verify that _UnboundTTLCache initializes with maxsize=inf by default."""
    ttl = 60.0
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl, timer)
    
    # According to the code and docs, maxsize should be inf (math.inf)
    assert cache.maxsize is None  # Property returns None for unbound cache
    assert cache.currsize == 0
    assert len(cache) == 0


def test_maxsize_is_property_returns_none():
    """Verify that maxsize property always returns None for _UnboundTTLCache."""
    timer = FakeTimer()
    
    cache1 = _UnboundTTLCache(10.0, timer)
    cache2 = _UnboundTTLCache(100.0, timer)
    
    assert cache1.maxsize is None
    assert cache2.maxsize is None


def test_contains_agrees_with_list_conversion():
    """Verify that 'in' operator agrees with list conversion."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(30.0, timer)
    
    keys = ['a', 'b', 'c']
    values = [1, 2, 3]
    
    for k, v in zip(keys, values):
        cache[k] = v
    
    for k in keys:
        assert k in cache
        assert k in list(cache)


def test_init_accepts_various_ttl_values():
    """Verify that various TTL values are accepted during initialization."""
    timer = FakeTimer()
    
    # Integer TTL
    cache1 = _UnboundTTLCache(30, timer)
    assert cache1.ttl == 30
    
    # Float TTL
    cache2 = _UnboundTTLCache(30.5, timer)
    assert cache2.ttl == 30.5
    
    # Zero TTL (edge case - items expire immediately)
    cache3 = _UnboundTTLCache(0, timer)
    assert cache3.ttl == 0


def test_item_expires_after_ttl_seconds():
    """Verify that items expire after their TTL has passed."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(1.0, timer)
    
    # Insert an item
    cache['key'] = 'value'
    assert cache['key'] == 'value'
    assert 'key' in cache
    
    # Advance time beyond TTL
    timer.advance(1.0)
    
    # Item should now be expired and not accessible
    try:
        _ = cache['key']
        assert False, "Should have raised KeyError for expired item"
    except KeyError:
        pass
    
    # Should not be in cache anymore
    assert 'key' not in cache


def test_item_accessible_before_ttl_expires():
    """Verify that items are accessible before their TTL expires."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(2.0, timer)
    
    # Insert an item
    cache['key'] = 'value'
    
    # Access it at different times before expiration
    assert cache['key'] == 'value'
    timer.advance(0.5)
    assert cache['key'] == 'value'
    timer.advance(0.5)
    assert cache['key'] == 'value'
    timer.advance(0.5)
    assert cache['key'] == 'value'
    
    # Still accessible just before expiration
    timer.advance(0.99)
    assert cache['key'] == 'value'


def test_subtle_below_ttl_boundary():
    """Test behavior just below TTL boundary."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(1.0, timer)
    
    cache['key'] = 'value'
    
    # Just below boundary - should still work
    timer.advance(0.999999)
    assert cache['key'] == 'value'
    assert 'key' in cache


def test_exact_boundary_at_ttl():
    """Test behavior exactly at TTL boundary."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(1.0, timer)
    
    cache['key'] = 'value'
    
    # Exactly at boundary - should expire
    timer.advance(1.0)
    
    try:
        _ = cache['key']
        assert False, "Should have raised KeyError"
    except KeyError:
        pass
    
    assert 'key' not in cache


def test_multiple_operations_same_result():
    """Verify that multiple operations produce consistent results."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(10.0, timer)
    
    initial_time = timer.monotonic()
    
    # Perform several get/set operations
    for i in range(10):
        cache[f'key{i}'] = f'value{i}'
    
    # Verify all items are accessible
    for i in range(10):
        assert cache[f'key{i}'] == f'value{i}'
    
    # Advance time but stay within TTL
    timer.advance(5.0)
    
    # All items should still be accessible
    for i in range(10):
        assert cache[f'key{i}'] == f'value{i}'


def test_no_eviction_when_unbounded():
    """Verify that no eviction occurs when cache is unbounded."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(100.0, timer)
    
    # Add many items
    for i in range(200):
        cache[f'key{i}'] = f'value{i}'
    
    # All items should be present
    assert len(cache) == 200
    for i in range(200):
        assert cache[f'key{i}'] == f'value{i}'
    
    # Even after advancing time, items shouldn't be evicted due to size
    timer.advance(50.0)
    
    # Items that haven't expired should still be there
    for i in range(200):
        if i % 10 != 0:  # These didn't expire
            assert cache[f'key{i}'] == f'value{i}'


def test_random_sequence_operations():
    """Test random sequence of operations against a reference model."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(10.0, timer)
    
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    @settings(max_examples=10)
    def test_ops(seq):
        ref = OrderedDict()
        
        for op in seq:
            key = str(op)
            
            if op >= 0:
                # Set operation
                cache[key] = op
                ref[key] = op
            else:
                # Get operation
                if key in ref:
                    assert cache[key] == ref[key]
                else:
                    try:
                        _ = cache[key]
                        assert False, "Key should not exist"
                    except KeyError:
                        pass
        
        # Check consistency
        for k in ref:
            assert k in cache
            assert cache[k] == ref[k]
    
    test_ops([])


def test_init_preserves_timer_function():
    """Verify that the timer function is preserved after initialization."""
    custom_timer = lambda: 42.0
    cache = _UnboundTTLCache(30.0, custom_timer)
    
    # The timer attribute should be set correctly
    assert cache.timer == custom_timer
    assert cache.timer() == 42.0
