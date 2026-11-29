from cachetools import *
import math
import time
from collections import OrderedDict
from hypothesis import given, strategies as st
import pytest
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

def make_ttu_fixed(ttl_seconds):

    def ttu(key, value, now):
        return now + ttl_seconds
    return ttu

def make_ttu_per_item(value_ttl):

    def ttu(key, value, now):
        return now + value_ttl.get(key, 1)
    return ttu

class TestExpireMethodBoundaries:

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10, timer=timer)

    def test_expire_explicit_time_parameter(self, cache_with_timer):
        """Test expire with explicit time parameter works correctly."""
        cache_with_timer['a'] = 'val_a'
        cache_with_timer['b'] = 'val_b'
        expired = list(cache_with_timer.expire(time=5))
        assert len(expired) == 0
        expired = list(cache_with_timer.expire(time=10))
        assert len(expired) == 2
