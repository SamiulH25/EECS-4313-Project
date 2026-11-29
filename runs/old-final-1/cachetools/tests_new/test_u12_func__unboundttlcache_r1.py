"""Tests for _UnboundTTLCache.__init__ and maxsize property."""
from cachetools import *
import math
import time
import pytest
from hypothesis import given, settings, strategies as st
from cachetools.func import _UnboundTTLCache

class FakeTimer:
    """Fake timer that returns a fixed value for deterministic tests."""

    def __init__(self, start_time=0.0):
        self._start = start_time
        self._elapsed = 0.0

    def monotonic(self):
        return self._start + self._elapsed

    def advance(self, seconds):
        self._elapsed += seconds

class FakeTimerWithMonotonic:
    """Fake timer implementing time.monotonic interface."""

    def __init__(self, start_time=0.0):
        self._start = start_time
        self._elapsed = 0.0

    def __call__(self):
        return self._start + self._elapsed

    def advance(self, seconds):
        self._elapsed += seconds

class FakeTimerMonotonic:
    """Fake timer that returns time.monotonic-compatible values."""

    def __init__(self, start_time=0.0):
        self._start = start_time
        self._elapsed = 0.0

    def __call__(self):
        return self._start + self._elapsed

def test_unbound_ttl_cache_ttl_at_exact_boundary():
    """Test TTL behavior at exact boundary (item expires exactly at TTL)."""
    fake_timer = FakeTimerWithMonotonic()
    cache = _UnboundTTLCache(ttl=10.0, timer=fake_timer)
    cache['key'] = 'value'
    fake_timer.advance(10.0)
    with pytest.raises(KeyError):
        _ = cache['key']
    assert 'key' not in cache
