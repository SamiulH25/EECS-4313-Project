from cachetools import *
import pytest
import math
from cachetools.func import _UnboundTTLCache
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0.0):
        self._now = start

    def monotonic(self):
        return self._now

    def advance(self, delta=1.0):
        self._now += delta

def test_cross_method_consistency_at_boundary():
    """k in cache and get(k) should agree at boundary conditions."""
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.monotonic)
    cache['boundary_key'] = 'boundary_value'
    timer.advance(5)
    in_result = 'boundary_key' in cache
    try:
        val = cache['boundary_key']
        get_result = True
    except KeyError:
        get_result = False
    assert in_result == get_result
