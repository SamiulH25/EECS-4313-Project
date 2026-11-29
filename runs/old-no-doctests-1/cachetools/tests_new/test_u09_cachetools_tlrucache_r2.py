"""Tests for TLRUCache focusing on boundary conditions and consistency."""
from cachetools import *
import collections
import heapq
import time
from cachetools import TLRUCache

class FakeTimer:
    """Fake timer for testing."""

    def __init__(self, start=0.0):
        self.value = start
        self._lock = False

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

    def __call__(self, *args, **kwargs):
        return self.value

    def __setitem__(self, key, value):
        self.value = value

    def get(self, key, default=None):
        return self.value

def make_ttu(now_func):
    """Create a ttu function that expires items after 1 second."""

    def ttu(key, value, now):
        return now + 1.0
    return ttu

def make_ttu_boundary(now_func):
    """Create a ttu function that expires items at exact time."""

    def ttu(key, value, now):
        return now + 0.0
    return ttu

def make_ttu_fine(now_func):
    """Create a ttu function with fine-grained expiration."""

    def ttu(key, value, now):
        return now + value.ttu_seconds
    return ttu

class FakeTimerWithSet:
    """Fake timer that can be set to specific values."""

    def __init__(self, start=0.0):
        self.value = start

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

    def __call__(self, *args, **kwargs):
        return self.value

    def set(self, new_value):
        self.value = new_value

def test_expire_with_none_time():
    """Test expire() with None time (uses current timer)."""
    timer = FakeTimerWithSet()
    ttu = make_ttu_boundary(timer)
    cache = TLRUCache(maxsize=10, ttu=ttu)
    cache['a'] = 'value_a'
    timer.set(0.0)
    expired = list(cache.expire(None))
    assert len(expired) == 1, f'Expected 1 expired item, got {len(expired)}'
