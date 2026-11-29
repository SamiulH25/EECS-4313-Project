from cachetools import *
import pytest
from cachetools import TLRUCache

class Timer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def __enter__(self):
        return self.time

    def __exit__(self, *args):
        pass

def test_contains_at_exact_expiry():
    """Test that __contains__ returns True when timer() == item.expires"""
    timer = Timer(10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache[1] = 'value1'
    timer.time = 20
    assert 1 in cache, f'Item should be in cache at exact expiry time, but got {1 in cache}'

def test_setitem_just_after_expiry():
    """Test that __setitem__ skips items when time > expires"""
    timer = Timer(10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    timer.time = 20.0001
    cache[1] = 'value1'
    assert 1 not in cache, f'Should skip setting item after expiry time'

def test_delitem_at_exact_expiry():
    """Test that __delitem__ works when time <= item.expires"""
    timer = Timer(10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache[1] = 'value1'
    timer.time = 20
    assert 1 in cache
    del cache[1]
    assert 1 not in cache, f'Should be able to delete item at exact expiry time'

def test_iter_at_exact_expiry():
    """Test that __iter__ includes items at exact expiry time"""
    timer = Timer(10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache[1] = 'value1'
    cache[2] = 'value2'
    timer.time = 20
    items = list(cache)
    assert 1 in items, f'Item 1 should be in iterator at exact expiry time, got {items}'
    assert 2 in items, f'Item 2 should be in iterator'

def test_iter_just_after_expiry():
    """Test that __iter__ excludes items just after expiry time"""
    timer = Timer(10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache[1] = 'value1'
    cache[2] = 'value2'
    timer.time = 20.0001
    items = list(cache)
    assert 1 not in items, f'Item 1 should not be in iterator after expiry time, got {items}'
    assert 2 in items, f'Item 2 should still be in iterator'
