"""Tests for TTLCache boundary conditions and risk points."""
from cachetools import *
import math
import pytest
from hypothesis import given, strategies as st
from cachetools import TTLCache

class FakeTimer:
    """A fake timer that returns a fixed time or increments on each call."""

    def __init__(self, start_time=0):
        self.time = start_time
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.time

    def advance(self, delta=1):
        self.time += delta

def make_cache(maxsize=5, ttl=2, start_time=0):
    """Create a TTLCache with a fake timer."""
    timer = FakeTimer(start_time)
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)

def test_contains_agrees_with_getitem_at_expiry_boundary():
    """Test that contains and getitem agree at the exact expiry boundary."""
    cache = make_cache(ttl=1, start_time=0)
    cache['key'] = 'value'
    assert 'key' in cache
    assert cache['key'] == 'value'
    cache.timer.advance(1)
    assert 'key' not in cache
    with pytest.raises(KeyError):
        cache['key']
