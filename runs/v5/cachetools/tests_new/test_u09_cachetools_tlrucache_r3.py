from cachetools import *
import math
from collections import OrderedDict
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start=0):
        self.time = start
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.time

    def tick(self):
        self.time += 1
        return self.time

def default_ttu(key, value, time):
    return time + 1

def test_contains_agrees_with_iter_at_boundary():
    """Test that __contains__ agrees with __iter__ at expiry boundary."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    for i in range(5):
        cache[i] = f'value{i}'
    timer.time = 10
    iter_items = set(cache)
    for i in range(5):
        contains_result = i in cache
        iter_result = i in iter_items
        assert contains_result == iter_result, f"At boundary time=10, 'in' disagrees with iter for key {i}: {contains_result} vs {iter_result}"
