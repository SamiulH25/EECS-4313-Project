"""Tests for TLRUCache focusing on boundary conditions and potential bugs."""
from cachetools import *
import math
import pytest
from hypothesis import given, strategies as st
from cachetools import TLRUCache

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

def default_ttu(_key, _value, _time):
    """Return infinity so items never expire by time alone."""
    return math.inf

class TestContainsBoundary:
    """Test __contains__ at expiration boundaries (L538 risk)."""

    def test_contains_exactly_at_expiry_includes_item(self):
        """Item should be included when current time equals expiry time."""
        timer = Timer()

        def my_ttu(k, v, t):
            return t + 1
        cache = TLRUCache(maxsize=10, ttu=my_ttu, timer=timer)
        cache[1] = 'one'
        assert 1 in cache
        timer.tick()
        assert 1 in cache
        timer.tick()
        assert 1 not in cache

    def test_contains_just_after_expiry_excludes_item(self):
        timer = Timer()

        def my_ttu(k, v, t):
            return t + 2
        cache = TLRUCache(maxsize=10, ttu=my_ttu, timer=timer)
        cache[1] = 'one'
        timer.tick()
        timer.tick()
        assert 1 in cache
        timer.tick()
        assert 1 not in cache

class TestDelItemBoundary:
    """Test __delitem__ at expiration boundaries (L574 risk)."""

    def test_delitem_exactly_at_expiry_raises_keyerror(self):
        """Deleting an item at exact expiry should raise KeyError."""
        timer = Timer()

        def my_ttu(k, v, t):
            return t + 1
        cache = TLRUCache(maxsize=10, ttu=my_ttu, timer=timer)
        cache[1] = 'one'
        timer.tick()
        with pytest.raises(KeyError):
            del cache[1]

class TestExpireBoundary:
    """Test expire method at expiration boundaries."""

    def test_expire_with_none_time_uses_current(self):
        timer = Timer()

        def my_ttu(k, v, t):
            return t + 1
        cache = TLRUCache(maxsize=10, ttu=my_ttu, timer=timer)
        cache[1] = 'one'
        cache[2] = 'two'
        expired = cache.expire(None)
        assert expired == []
        timer.tick()
        timer.tick()
        expired = cache.expire(None)
        assert expired == [(1, 'one'), (2, 'two')]
