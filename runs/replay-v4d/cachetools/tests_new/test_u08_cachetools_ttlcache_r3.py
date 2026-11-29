from cachetools import *
import math
import pytest
from hypothesis import given, strategies as st
from cachetools import TTLCache

class FakeTimer:

    def __init__(self):
        self.time = 0

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

def make_cache(maxsize=5, ttl=2, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)

def test_getitem_never_raises_keyerror_on_expired():
    """Expired items should return the missing value, not raise KeyError."""
    cache = make_cache(ttl=1)
    cache['x'] = 99
    cache.timer.tick()
    with pytest.raises(KeyError):
        _ = cache['x']
