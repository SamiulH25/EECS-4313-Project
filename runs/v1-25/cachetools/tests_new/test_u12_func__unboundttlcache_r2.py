import math
import time
from unittest.mock import MagicMock
import pytest
import hypothesis
from hypothesis import given, strategies as st
from cachetools.func import _UnboundTTLCache

class FakeTimer:
    """A fake timer that returns a fixed value to test TTL behavior."""

    def __init__(self, start_time):
        self.start_time = start_time

    def __call__(self):
        return self.start_time

class MockTimer:
    """Mock timer object for testing custom timer injection."""

    def __init__(self):
        pass

def create_cache_with_timer(ttl_value, timer=None):
    """Helper to create cache with specific timer."""
    if timer is None:
        return _UnboundTTLCache(ttl_value, time.monotonic)
    else:
        return _UnboundTTLCache(ttl_value, timer)

def test_maxsize_property_returns_math_inf():
    """Test that maxsize property returns math.inf, not None."""
    cache = _UnboundTTLCache(60.0, time.monotonic)
    assert cache.maxsize == math.inf, f'Expected math.inf but got {cache.maxsize}'

def test_maxsize_is_unbounded_for_any_ttl():
    """Test that maxsize is always unbounded regardless of TTL value."""
    for ttl in [0, 1, 60, 3600, 99999]:
        cache = _UnboundTTLCache(ttl, time.monotonic)
        assert cache.maxsize == math.inf, f'TTL={ttl}: Expected math.inf but got {cache.maxsize}'

@given(st.integers(min_value=0, max_value=100), st.floats(min_value=0.0, max_value=100.0))
def test_cache_ttl_with_random_values(ttl_int, ttl_float):
    """Test cache behavior with various TTL values using hypothesis."""
    fake_timer = FakeTimer(0.0)
    cache = _UnboundTTLCache(ttl_float, fake_timer)
    cache['test_key'] = 'test_value'
    assert cache['test_key'] == 'test_value'
    assert cache.maxsize == math.inf
