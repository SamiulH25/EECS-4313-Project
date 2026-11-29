"""Tests for TLRUCache focusing on boundary conditions and potential bugs."""
from cachetools import *
import math
import pytest
from hypothesis import given, strategies as st
from cachetools import TLRUCache

class Timer:

    def __init__(self, auto=False):
        self.auto = auto
        self.time = 0

    def __call__(self):
        if self.auto:
            self.time += 1
        return self.time

    def tick(self):
        self.time += 1

def default_ttu(_key, _value, _time):
    """Return infinity so items never expire by time alone."""
    return math.inf

class TestExpireBoundary:
    """Test expire method at expiration boundaries."""

    def test_expire_with_none_time_uses_current(self):
        timer = Timer()

        def my_ttu(k, v, t):
            return t + 1
        cache = TLRUCache(maxsize=10, ttu=my_ttu, timer=timer)
        cache[1] = 'one'
        cache[2] = 'two'
        expired = cache.expire(None)
        assert expired == []
        timer.tick()
        timer.tick()
        expired = cache.expire(None)
        assert expired == [(1, 'one'), (2, 'two')]
