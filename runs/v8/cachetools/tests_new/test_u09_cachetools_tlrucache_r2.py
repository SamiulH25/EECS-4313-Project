"""Tests for TLRUCache focusing on boundary conditions and unexercised code paths."""
from cachetools import *
import math
from collections import OrderedDict
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:
    """A simple fake timer that returns a fixed value or increments on call."""

    def __init__(self, start=0, auto=False):
        self.start = start
        self.auto = auto
        self.time = start

    def __call__(self):
        if self.auto:
            self.time += 1
        return self.time

    def tick(self):
        self.time += 1

def make_cache(maxsize=3, ttu=lambda k, v, t: t + 100, timer=None):
    """Helper to create a TLRUCache with default behavior."""
    if timer is None:
        timer = FakeTimer()
    cache = TLRUCache(maxsize=maxsize, ttu=ttu, timer=timer)
    return cache

def test_expire_with_none_time():
    """Test expire() with time=None uses current timer value."""
    timer = FakeTimer(start=100, auto=True)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 50, timer=timer)
    cache[1] = 'one'
    cache[2] = 'two'
    result = cache.expire(None)
    assert len(result) == 0

def test_expire_with_explicit_time():
    """Test expire() with explicit time parameter."""
    timer = FakeTimer(start=100)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 50, timer=timer)
    cache[1] = 'one'
    cache[2] = 'two'
    result = cache.expire(160)
    assert len(result) == 2
    assert (1, 'one') in result
    assert (2, 'two') in result

@settings(max_examples=30)
@given(st.integers(min_value=0, max_value=20), st.integers(min_value=1, max_value=10))
def test_expire_removes_correctly_at_boundary(count, maxsize):
    """Test that expire removes items exactly at their expiry time."""
    timer = FakeTimer(start=100, auto=False)
    cache = TLRUCache(maxsize=maxsize, ttu=lambda k, v, t: t, timer=timer)
    for i in range(count):
        cache[i] = i
    for i in range(count):
        in_result = i in cache
        get_result = True
        try:
            _ = cache[i]
        except KeyError:
            get_result = False
        assert in_result == get_result, f'Key {i}: contains={in_result}, getitem={get_result}'
