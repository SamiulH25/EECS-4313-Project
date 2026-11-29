"""Tests for TTLCache boundary conditions and consistency."""
from cachetools import *
import pytest
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

    def set_time(self, t):
        self.time = t

def test_getitem_at_exact_expiry_boundary():
    """Test that __getitem__ agrees with __contains__ at exact expiry."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=3, timer=timer)
    cache['x'] = 'x_value'
    timer.set_time(3)
    contains_result = 'x' in cache
    try:
        get_result = cache['x']
        get_success = True
    except KeyError:
        get_success = False
    assert contains_result == get_success, f'Mismatch: in={contains_result}, get success={get_success}'
