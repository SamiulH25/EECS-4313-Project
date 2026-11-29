"""Pytest tests for TTLCache that expose bugs at risk points."""
from cachetools import *
import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TTLCache

class FakeTimer:
    """A deterministic fake timer for testing."""

    def __init__(self, start=0):
        self.time = start
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.time

    def tick(self):
        self.time += 1

    def reset(self):
        self.time = 0
        self.call_count = 0

class TestTTLCacheBugs:
    """Tests targeting specific bug locations in TTLCache."""

    def test_contains_at_exact_expiry_is_true(self):
        """__contains__ uses < comparison (line 408), should be <= for consistency."""
        timer = FakeTimer(0)
        cache = TTLCache(maxsize=10, ttl=5, timer=timer)
        cache['x'] = 1
        timer.time = 5
        assert 'x' in cache, '__contains__ should return True at exact expiry'
