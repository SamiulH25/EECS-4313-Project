"""Tests for TLRUCache focusing on untested boundary conditions and risk points."""
from cachetools import *
import math
from collections import OrderedDict
from cachetools import TLRUCache

class FakeTimer:
    """A fake timer that returns a fixed value or increments on each call."""

    def __init__(self, start_time=0):
        self.time = start_time
        self.call_count = 0

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1
        self.call_count += 1

    @property
    def time(self):
        return self._time

    @time.setter
    def time(self, value):
        self._time = value

class FixedTtu:
    """Fixed time-to-use function that always returns the same expiration time."""

    def __init__(self, expires_at):
        self.expires_at = expires_at

    def __call__(self, key, value, now):
        return self.expires_at

def test_iter_includes_non_removed_items_only():
    """Test that iteration only includes non-removed items.
    
    Line 581 has `or not curr.removed` condition. Removed items should never appear.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(math.inf)
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    del cache['b']
    items = list(cache)
    assert 'b' not in items, 'Deleted item should not appear in iteration'
    assert 'a' in items, 'Non-deleted item should appear'
    assert 'c' in items, 'Non-deleted item should appear'
