from cachetools import *
import math
import pytest
from hypothesis import given, strategies as st
from cachetools import TTLCache

class Timer:

    def __init__(self, auto=False):
        self.auto = auto
        self.time = 0

    def __call__(self):
        if self.auto:
            self.time += 1
        return self.time

    def tick(self):
        self.time += 1

class TestTTLCacheBoundaryConditions:

    @pytest.fixture
    def cache_with_timer(self):
        timer = Timer()
        return TTLCache(maxsize=5, ttl=2, timer=timer)

    def test_delitem_at_expiration_boundary_equal_time(self, cache_with_timer):
        """Test that delitem can delete item at exact expiration boundary."""
        timer = cache_with_timer.timer
        key = 'test_key'
        value = 'test_value'
        cache_with_timer[key] = value
        for _ in range(2):
            timer.tick()
        with pytest.raises(KeyError):
            del cache_with_timer[key]
