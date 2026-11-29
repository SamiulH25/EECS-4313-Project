from cachetools import *
import math
import time
from cachetools.func import _UnboundTTLCache
from cachetools.func import TTLCache
import pytest
from hypothesis import given, strategies as st

class FakeTimer:

    def __init__(self, start=0):
        self._time = start

    def monotonic(self):
        return self._time

    def advance(self, delta):
        self._time += delta

class TestUnboundTTLCacheBoundary:

    def test_contains_agrees_with_getitem_at_expiry(self):
        timer = FakeTimer()
        cache = _UnboundTTLCache(ttl=5, timer=timer.monotonic)
        cache[1] = 'item1'
        timer.advance(5)
        try:
            cache[1]
            reachable = True
        except KeyError:
            reachable = False
        assert (1 in cache) == reachable
