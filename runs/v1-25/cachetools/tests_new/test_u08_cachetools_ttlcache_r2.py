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

def test_iter_at_exact_expiry_boundary():
    """Iterator should include items at exact expiry."""
    cache = make_cache(maxsize=5, ttl=1.0)
    cache['x'] = 'val_x'
    cache.timer.advance(1.0)
    keys = list(cache)
    assert 'x' in keys, 'Item at exact expiry should be yielded by iterator'

def test_expire_at_exact_boundary():
    """expire() should not remove items at exact expiry."""
    cache = make_cache(maxsize=5, ttl=1.0)
    cache['y'] = 'val_y'
    cache.timer.advance(1.0)
    expired = cache.expire(cache.timer.time)
    assert len(expired) == 0, 'No items should expire at exact boundary'
    assert 'y' in cache

def test_metamorphic_insertion_order_independence():
    """Expiry should be independent of insertion order."""
    timer = FakeTimer(start=0.0)
    cache1 = make_cache(maxsize=3, ttl=1.0, timer=timer)
    cache2 = make_cache(maxsize=3, ttl=1.0, timer=FakeTimer(start=0.0))
    for i, val in enumerate(['a', 'b', 'c']):
        cache1[i] = val
        cache2[f'k{i}'] = val
    timer.advance(1.0)
    assert len(cache1) == len(cache2), f'Different sizes: {len(cache1)} vs {len(cache2)}'
    assert len(list(cache1)) == 1 or len(list(cache2)) == 1, 'Should have 1 item after expiry'

def test_multiple_sequential_expirations():
    """Multiple items should expire correctly over time."""
    timer = FakeTimer(start=0.0)
    cache = make_cache(maxsize=5, ttl=1.0, timer=timer)
    for i in range(5):
        cache[i] = f'v{i}'
    timer.advance(1.0)
    assert '0' not in cache
    assert len(cache) >= 1
    timer.advance(1.0)
    assert len(cache) == 0
