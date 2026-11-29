from cachetools import *
import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start_time=0):
        self._time = start_time

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

    def set_time(self, t):
        self._time = t

def default_ttu(_key, _value, _time):
    """Returns infinity - items never expire."""
    return float('inf')

def finite_ttu(_key, _value, _time):
    """Returns time + 1 - items expire after 1 tick."""
    return _time + 1

def instant_ttu(_key, _value, _time):
    """Returns same time - items are instantly expired."""
    return _time

def test_expire_without_time_uses_current_timer():
    """Test that expire(None) uses current timer value."""
    timer = FakeTimer(start_time=10)
    cache = TLRUCache(maxsize=10, ttu=finite_ttu, timer=timer)
    cache[1] = 'one'
    assert len(cache) == 1
    timer.set_time(10)
    expired = list(cache.expire(None))
    assert len(expired) == 0
    assert len(cache) == 1
    timer.set_time(12)
    expired = list(cache.expire(None))
    assert len(expired) == 1
    assert expired[0][0] == 1
    assert len(cache) == 0
