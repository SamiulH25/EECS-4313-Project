from cachetools import *
import math
import time as time_module
from collections import OrderedDict
import pytest
from hypothesis import given, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start=0):
        self._time = start

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

    def reset(self, t=0):
        self._time = t

def default_ttu(_key, _value, _time):
    """Returns infinity, so items never expire."""
    return float('inf')

@pytest.fixture
def cache_with_inf_ttu():
    timer = FakeTimer()
    yield TLRUCache(maxsize=2, ttu=default_ttu, timer=timer)

def test_expire_with_none_time(cache_with_inf_ttu):
    """expire(None) should remove and return expired items."""
    cache_with_inf_ttu[1] = 1
    result = cache_with_inf_ttu.expire(None)
    assert result == [], f'Expected empty list, got {result}'
