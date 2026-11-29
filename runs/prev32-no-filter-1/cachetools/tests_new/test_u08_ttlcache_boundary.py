from cachetools import *
import time
from cachetools import TTLCache

class Timer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

def test_ttl_expiration_at_exact_boundary():
    """Test that items expire exactly at timer() + ttl (not before)."""
    timer = Timer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['a'] = 1
    assert timer() == 5
    assert 'a' in cache, 'Item should exist at exact expiration time'
    assert cache['a'] == 1

def test_ttl_contains_at_exact_boundary():
    """Test __contains__ at exact expiration boundary."""
    timer = Timer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['a'] = 1
    timer.time = 5
    assert 'a' in cache, '__contains__ should return True at exact expiration'

def test_ttl_setitem_expiration_calculation():
    """Test that expiration time is calculated correctly."""
    timer = Timer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['a'] = 1
    timer.time = 5
    assert 'a' in cache, 'Item should exist at exact expiration'

def test_ttl_iter_at_exact_boundary():
    """Test iteration at exact expiration boundary."""
    timer = Timer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    timer.time = 5
    items = list(cache)
    assert 'a' in items or 'b' in items, 'Items should be iterable at exact expiration'
