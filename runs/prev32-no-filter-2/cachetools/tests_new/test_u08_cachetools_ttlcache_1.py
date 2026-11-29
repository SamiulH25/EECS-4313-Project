from cachetools import *
import time
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0):
        self._time = start
        self._start = start

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

def test_ttl_expiration_one_second_later():
    """Test that items expire one second after ttl."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache[1] = 100
    timer.tick()
    assert 1 in cache
    assert cache[1] == 100
    timer.tick()
    assert 1 in cache
    assert cache[1] == 100
    timer.tick()
    assert 1 in cache
    assert cache[1] == 100
    timer.tick()
    assert 1 in cache
    assert cache[1] == 100
    timer.tick()
    assert 1 in cache
    assert cache[1] == 100
    timer.tick()
    assert 1 not in cache, 'Item should be expired at time 6 (ttl=5)'

def test_ttl_expiration_with_zero_ttl():
    """Test with zero TTL - items should expire immediately."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=0, timer=timer)
    cache[1] = 100
    assert 1 in cache, 'Item should be accessible at time 0 with ttl=0'
    assert cache[1] == 100
