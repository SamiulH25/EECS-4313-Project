from cachetools import *
import math
from collections import OrderedDict
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0):
        self.time = start
        self._lock = False

    def __call__(self):
        return self.time

    def __enter__(self):
        self._lock = True
        return self.time

    def __exit__(self, *args):
        self._lock = False

    def tick(self):
        self.time += 1

def make_cache(ttl=math.inf, timer=None):
    if timer is None:
        timer = FakeTimer()
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    return cache

def ref_contains(timer, links_data, key):
    """Reference implementation for contains at exact boundary."""
    if key not in links_data:
        return False
    expires = links_data[key]
    now = timer.time
    return now <= expires

def test_differential_contains_vs_getitem_random():
    """Differential test: contains and getitem must agree at all boundaries."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=10, timer=timer)
    import random
    random.seed(42)
    for _ in range(100):
        key = f'key_{random.randint(0, 99)}'
        value = random.randint(0, 1000)
        cache[key] = value
        for offset in [-1, 0, 1, 2, 5, 10, 11]:
            timer.time = 0 + offset
            try:
                val = cache[key]
                reachable = True
            except KeyError:
                reachable = False
            in_cache = key in cache
            assert in_cache == reachable, f'Mismatch at t={offset}: key in cache={in_cache}, getitem reachable={reachable}'
