"""Pytest tests for TTLCache boundary conditions and consistency."""
from cachetools import *
import math
from cachetools import TTLCache
from hypothesis import given, settings, strategies as st
import pytest

class FakeTimer:
    """Fake timer that returns a fixed time value."""

    def __init__(self, start_time=0):
        self.time = start_time

    def __call__(self):
        return self.time

class AutoTickTimer:
    """Timer that auto-increments on each call."""

    def __init__(self, start_time=0):
        self.time = start_time
        self.auto = True

    def __call__(self):
        self.time += 1
        return self.time

class TestTTLCacheHypothesis:
    """Property-based tests using hypothesis."""

    @given(st.integers(min_value=-5, max_value=10), st.integers(min_value=1, max_value=10), st.integers(min_value=0, max_value=20))
    @settings(max_examples=50)
    def test_contains_getitem_consistency(self, key, ttl, start_time):
        """Test that contains and getitem agree on all cases."""
        timer = FakeTimer(start_time=start_time)
        cache = TTLCache(maxsize=10, ttl=ttl, timer=timer)
        cache[key] = 'value'
        for offset in [-1, 0, 1, 2]:
            timer.time = start_time + ttl + offset
            contains_result = key in cache
            try:
                cache[key]
                getitem_reachable = True
            except KeyError:
                getitem_reachable = False
            assert contains_result == getitem_reachable, f'Mismatch at offset {offset}: contains={contains_result}, getitem={getitem_reachable}'
