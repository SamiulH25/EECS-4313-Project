from cachetools import *
import math
import time
from collections import OrderedDict
from hypothesis import given, strategies as st
import pytest
from cachetools.func import _UnboundTTLCache

class FakeTimer:
    """A simple fake timer for testing."""

    def __init__(self, start=0.0):
        self._time = start

    def monotonic(self):
        return self._time

    def advance(self, seconds):
        self._time += seconds

class ReferenceTTLCache:
    """Reference implementation of TTL cache behavior."""

    def __init__(self, ttl, timer):
        self._data = OrderedDict()
        self._ttl = ttl
        self._timer = timer
        self._now = timer.monotonic()

    def _now(self):
        return self._now

    def set(self, key, value):
        self._data[key] = (value, self._now)

    def get(self, key):
        if key in self._data:
            value, timestamp = self._data[key]
            if self._now - timestamp <= self._ttl:
                return value
            del self._data[key]
        return None

    def __contains__(self, key):
        if key not in self._data:
            return False
        value, timestamp = self._data[key]
        return self._now - timestamp <= self._ttl

    def __delitem__(self, key):
        del self._data[key]

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        value, timestamp = self._data[key]
        if self._now - timestamp <= self._ttl:
            return value
        del self._data[key]
        raise KeyError(key)

    def __len__(self):
        return len(self._data)

    def clear(self):
        self._data.clear()

    def expire(self):
        expired = []
        now = self._now
        to_remove = [k for k, (v, ts) in self._data.items() if now - ts > self._ttl]
        for k in to_remove:
            del self._data[k]
            expired.append(k)
        return expired

def test_contains_agrees_with_getitem_at_boundary():
    """Test that 'in' and getitem agree at expiration boundary."""
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.monotonic)
    cache[1] = 'value1'
    timer.advance(5)
    in_cache = 1 in cache
    try:
        cache[1]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert in_cache == getitem_ok
    timer.advance(0.0001)
    in_cache = 1 in cache
    try:
        cache[1]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert in_cache == getitem_ok
