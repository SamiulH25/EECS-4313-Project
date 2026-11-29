"""Tests for TTLCache boundary conditions and consistency."""
from cachetools import *
import collections
import time
from datetime import datetime, timedelta
from hypothesis import given, settings, strategies as st
import pytest
from cachetools import TTLCache

class FakeTimer:
    """A fake timer that returns a fixed value."""

    def __init__(self, value):
        self.value = value
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.value

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

class FakeTimerWithIncrement:
    """A fake timer that increments on each call."""

    def __init__(self, start_value):
        self.value = start_value
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.value

    def __enter__(self):
        val = self.value
        self.value += 1
        return val

    def __exit__(self, *args):
        pass

def make_timer_fixed(value):
    """Create a timer that always returns the same value."""
    t = FakeTimer(value)
    return (t, t)

def make_timer_incrementing(start_value):
    """Create a timer that increments on each call."""
    t = FakeTimerWithIncrement(start_value)
    return (t, t)

def make_timer_with_context(value):
    """Create a timer that works with context manager."""

    class ContextTimer:

        def __init__(self, value):
            self.value = value
            self.call_count = 0

        def __call__(self):
            self.call_count += 1
            return self.value

        def __enter__(self):
            return self.value

        def __exit__(self, *args):
            pass
    t = ContextTimer(value)
    return (t, t)

def test_getitem_with_equal_expiry_time():
    """Test that items with exact expiry time raise KeyError."""
    timer, _ = make_timer_fixed(100)
    cache = TTLCache(maxsize=10, ttl=10, timer=timer)
    cache['key'] = 'value'
    assert cache['key'] == 'value'
    timer.value = 110
    with pytest.raises(KeyError):
        cache['key']

def test_setitem_with_zero_ttl():
    """Test that items with zero TTL expire immediately."""
    timer, _ = make_timer_fixed(100)
    cache = TTLCache(maxsize=10, ttl=0, timer=timer)
    cache['key'] = 'value'
    with pytest.raises(KeyError):
        cache['key']

def test_differential_contains_getitem_consistency():
    """Test that __contains__ and __getitem__ agree at all boundary points."""
    timer, _ = make_timer_fixed(100)
    cache = TTLCache(maxsize=10, ttl=10, timer=timer)
    cache['key'] = 'value'
    for test_time in [99, 100, 101, 105, 110]:
        timer.value = test_time
        in_cache = 'key' in cache
        try:
            cache['key']
            getitem_works = True
        except KeyError:
            getitem_works = False
        assert in_cache == getitem_works, f'Mismatch at timer={test_time}'
