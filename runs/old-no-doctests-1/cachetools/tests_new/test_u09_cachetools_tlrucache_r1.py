"""pytest tests for TLRUCache boundary conditions and expiration logic."""
from cachetools import *
import math
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
from cachetools import TLRUCache

class DeterministicTimer:
    """A timer that returns a fixed value or increments on each call."""

    def __init__(self, start=0):
        self._time = start
        self._auto = False

    def __call__(self):
        if self._auto:
            self._time += 1
        return self._time

    def tick(self):
        self._time += 1

    def set_time(self, t):
        self._time = t

def default_ttu(_key, _value, _time):
    """Default ttu that makes items never expire."""
    return math.inf

def expires_at(_key, value, time):
    """TTU function that sets expiration to a specific time."""
    return time + value

def expires_in_seconds(_key, value, time):
    """TTU function that sets expiration based on value (seconds to use)."""
    return time + value

class TestTLRUCacheDifferential:
    """Differential tests comparing against reference model."""

    @given(st.integers(min_value=0, max_value=10), st.lists(st.integers(min_value=0, max_value=100), max_size=20))
    @settings(max_examples=50)
    def test_contains_vs_list(self, current_time, values):
        """(k in c) should equal bool(k in list(c))."""
        timer = DeterministicTimer(start=current_time)
        cache = TLRUCache(maxsize=10, ttu=expires_in_seconds, timer=timer)
        for i, val in enumerate(values):
            cache[i] = val
            timer.tick()
        for t in range(10):
            timer.set_time(t)
            for key in cache:
                assert (key in cache) == (key in list(cache))

    @given(st.integers(min_value=0, max_value=10), st.lists(st.integers(min_value=0, max_value=100), max_size=20))
    @settings(max_examples=50)
    def test_getitem_vs_contains(self, current_time, values):
        """c[k] should succeed iff k in c."""
        timer = DeterministicTimer(start=current_time)
        cache = TLRUCache(maxsize=10, ttu=expires_in_seconds, timer=timer)
        for i, val in enumerate(values):
            cache[i] = val
            timer.tick()
        for t in range(10):
            timer.set_time(t)
            for key in cache:
                try:
                    _ = cache[key]
                    got_it = True
                except KeyError:
                    got_it = False
                assert got_it == (key in cache)
