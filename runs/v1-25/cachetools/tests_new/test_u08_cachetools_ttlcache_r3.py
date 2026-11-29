import math
import time
from collections import OrderedDict
import pytest
from hypothesis import given, strategies as st
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0.0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

class TestTTLCacheR3:

    @pytest.fixture
    def cache(self):
        timer = FakeTimer()
        return TTLCache(maxsize=5, ttl=10.0, timer=timer)

    def test_iter_at_exact_expiry_boundary_includes_item(self):
        """Iterator should include items at exact expiry boundary."""

        class ExactTimer:

            def __init__(self, base_time, ttl_val):
                self.base_time = base_time
                self.ttl_val = ttl_val

            def __call__(self):
                return self.base_time
        timer = ExactTimer(0.0, 1.0)
        cache = TTLCache(maxsize=2, ttl=1.0, timer=timer)
        cache['a'] = 'a'
        cache['b'] = 'b'
        items = list(cache)
        assert len(items) == 2
        timer.base_time = 1.0
        items = list(cache)
        assert len(items) == 2, f'Expected 2 items at exact expiry, got {len(items)}: {items}'
