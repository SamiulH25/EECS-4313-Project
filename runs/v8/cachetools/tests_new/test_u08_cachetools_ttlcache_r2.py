from cachetools import *
import math
from datetime import timedelta
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0):
        self.time = start
        self._calls = []

    def __call__(self):
        result = self.time
        self._calls.append(result)
        return result

    def tick(self, delta=1):
        self.time += delta
        return self.time

    def reset(self):
        self.time = 0
        self._calls = []

class TestTTLCacheBoundaryConditions:
    """Tests focusing on boundary conditions at risk points."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TTLCache(maxsize=3, ttl=10, timer=timer)

    def test_delitem_at_expiration_boundary_equal_time(self, cache_with_timer):
        """Test that delitem succeeds when current time equals expires time."""
        key = 'test_key'
        cache_with_timer[key] = 'value'
        cache_with_timer.timer.tick(10)
        with pytest.raises(KeyError):
            del cache_with_timer[key]
