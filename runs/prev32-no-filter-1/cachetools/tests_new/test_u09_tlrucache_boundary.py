from cachetools import *
import time
from cachetools import TLRUCache

class Timer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

def test_ttu_expiration_at_exact_boundary_contains():
    """Test that items exist at exact ttu boundary in __contains__."""
    timer = Timer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda: 5, timer=timer)
    cache['a'] = 1
    timer.time = 5
    assert 'a' in cache, 'Item should exist at exact ttu expiration'

def test_ttu_expiration_at_exact_boundary_getitem():
    """Test that items can be retrieved at exact ttu boundary."""
    timer = Timer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda: 5, timer=timer)
    cache['a'] = 1
    timer.time = 5
    assert cache['a'] == 1, 'Item should be retrievable at exact ttu expiration'

def test_ttu_expiration_after_boundary():
    """Test that items expire after ttu + timer."""
    timer = Timer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda: 5, timer=timer)
    cache['a'] = 1
    timer.time = 6
    assert 'a' not in cache, 'Item should be expired after ttu'

def test_ttu_iter_at_exact_boundary():
    """Test iteration at exact ttu expiration boundary."""
    timer = Timer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda: 5, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    timer.time = 5
    items = list(cache)
    assert len(items) == 2, 'Both items should be iterable at exact ttu expiration'

def test_ttu_setitem_expiration_calculation():
    """Test that expiration time is calculated correctly with ttu."""
    timer = Timer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda: 5, timer=timer)
    cache['a'] = 1
    timer.time = 5
    assert 'a' in cache, 'Item should exist at exact ttu expiration'

def test_ttu_delitem_at_exact_boundary():
    """Test __delitem__ at exact ttu expiration boundary."""
    timer = Timer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda: 5, timer=timer)
    cache['a'] = 1
    timer.time = 5
    assert cache.pop('a') == 1, 'Item should be deletable at exact ttu expiration'
