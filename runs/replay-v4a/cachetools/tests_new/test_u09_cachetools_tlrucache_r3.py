from cachetools import *
import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, initial=0):
        self._time = initial
        self._lock = False

    def __call__(self):
        return self._time

    @property
    def time(self):
        return self._time

    def tick(self):
        self._time += 1

    def reset(self, value=0):
        self._time = value

class TimerBasedTest:

    @pytest.fixture
    def timer(self):
        return FakeTimer()

    @pytest.fixture
    def cache_with_timer(self, timer):
        return TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10, timer=timer)

def test_expire_removes_only_genuinely_expired_items():
    """expire should only remove items whose TTL has truly passed."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 3, timer=timer)
    cache[1] = 'a'
    cache[2] = 'b'
    cache[3] = 'c'
    timer.tick()
    timer.tick()
    result = cache.expire(None)
    assert len(result) == 0, f'No items should be expired at t=2, but got {result}'
    assert len(cache) == 3
