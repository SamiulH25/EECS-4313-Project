"""Tests for TLRUCache exposing bugs at risk points."""
from cachetools import *
import math
from collections import OrderedDict
from cachetools import TLRUCache

class Timer:

    def __init__(self, auto=False, start=0):
        self.auto = auto
        self.time = start

    def __call__(self):
        if self.auto:
            self.time += 1
        return self.time

    def tick(self):
        self.time += 1

class TLRUTestCache(TLRUCache):

    def default_ttu(_key, _value, _time):
        return math.inf

    def __init__(self, maxsize, ttu=default_ttu, **kwargs):
        super().__init__(maxsize, ttu, **kwargs)

def test_expire_with_time_argument():
    """expire() with explicit time should work correctly."""
    cache = TLRUTestCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=Timer(start=0))
    cache[1] = 1
    cache[2] = 2
    expired = list(cache.expire(6))
    assert len(expired) == 2
