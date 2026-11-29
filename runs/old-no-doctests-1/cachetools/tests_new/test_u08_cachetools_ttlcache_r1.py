"""Test TTLCache boundary conditions and consistency."""
from cachetools import *
import math
from collections import OrderedDict
from datetime import timedelta
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TTLCache

class FakeTimer:
    """A fake timer that returns a deterministic value."""

    def __init__(self, start=0):
        self.time = start
        self._lock = []

    def __call__(self):
        return self.time

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def set(self, t):
        self.time = t

    def tick(self):
        self.time += 1

def create_cache(timer=None, maxsize=3, ttl=2):
    """Create a TTLCache with a fake timer."""
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)

class TestTTLCacheContainsGetitemConsistency:
    """Test that __contains__ and __getitem__ agree at expiration boundaries."""

    def test_contains_and_getitem_agree_at_exact_expiry(self):
        """Item at exact expiry should be handled consistently."""
        cache = create_cache(ttl=1)
        cache[1] = 100
        cache.timer.set(1)
        in_cache = 1 in cache
        try:
            cache[1]
            got_value = True
        except KeyError:
            got_value = False
        assert in_cache == got_value, f'__contains__={in_cache}, __getitem__={got_value}'
