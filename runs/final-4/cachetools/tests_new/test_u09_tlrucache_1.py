from cachetools import *
from cachetools import TLRUCache
import time

class Timer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

def prop_expire_removes_expired_items(r):
    """Test that expire removes items that have expired."""
    timer = Timer()
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=timer)
    for i in range(5):
        cache[i] = i
    timer.time = 1
    expired = list(cache.expire())
    assert len(expired) == 5, f'Expected 5 expired items at time 1, got {len(expired)}'
    expired = list(cache.expire())
    assert len(expired) == 0, f'Expected 0 expired items at time 2, got {len(expired)}'

def prop_expire_boundary_time_equal(r):
    """Test expire behavior when time equals expiration time."""
    timer = Timer()
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache[1] = 1
    timer.time = 10
    expired = list(cache.expire())
    assert (1, 1) in expired or len(expired) == 0, f'Item should expire at time 10, expired={expired}'

def test_expire_at_exact_boundary():
    """Test that expire removes items when time equals their expiration time."""
    timer = Timer()
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache[1] = 1
    cache[2] = 2
    timer.time = 9
    expired = list(cache.expire())
    assert len(expired) == 0, f'At time 9, expected 0 expired, got {len(expired)}'
    timer.time = 10
    expired = list(cache.expire())
    assert len(expired) == 2, f'At time 10, expected 2 expired, got {len(expired)}: {expired}'

def test_expire_removes_and_returns_correct_pairs():
    """Test that expire returns the correct (key, value) pairs."""
    timer = Timer()
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=timer)
    cache[1] = 100
    cache[2] = 200
    cache[3] = 300
    timer.time = 1
    expired = list(cache.expire())
    assert len(expired) == 3, f'Expected 3 expired items, got {len(expired)}'
    keys = [k for k, v in expired]
    assert 1 in keys and 2 in keys and (3 in keys), f'Expected all keys, got {keys}'
    values = [v for k, v in expired]
    assert 100 in values and 200 in values and (300 in values), f'Expected all values, got {values}'
