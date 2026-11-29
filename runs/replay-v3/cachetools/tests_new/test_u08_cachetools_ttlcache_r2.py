from cachetools import *
import math
import time as real_time
from collections import OrderedDict
import pytest
from hypothesis import given, strategies as st
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0.0):
        self.current = start
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.current

    def advance(self, delta):
        self.current += delta

    @property
    def time(self):
        return self.current

def make_cache(maxsize=3, ttl=1.0, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)

def test_contains_at_exact_expiry_boundary():
    """Items with current time == expires should be considered present."""
    cache = make_cache(maxsize=5, ttl=1.0)
    cache['a'] = 'val_a'
    cache.timer.advance(1.0)
    assert 'a' in cache, 'Item should still be in cache at exact expiry'

def test_delitem_with_expired_item():
    """Deleting an expired item should not raise KeyError."""
    cache = make_cache(maxsize=5, ttl=1.0)
    cache['c'] = 'val_c'
    cache.timer.advance(1.0)
    del cache['c']
    assert 'c' not in cache
