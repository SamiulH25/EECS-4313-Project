from cachetools import *
from cachetools import TLRUCache
from datetime import datetime, timedelta

class Timer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

def test_expire_boundary_time_parameter():
    """Test expire with time parameter at boundary."""
    timer = Timer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    expired = list(cache.expire(9))
    assert len(expired) == 0
    expired = list(cache.expire(10))
    assert len(expired) >= 1
    assert 'a' in [k for k, v in expired]
