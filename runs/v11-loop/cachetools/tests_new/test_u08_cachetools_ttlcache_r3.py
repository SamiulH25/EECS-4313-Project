"""Tests for TTLCache expiration boundary conditions."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
import random
from cachetools import TTLCache
from datetime import datetime, timedelta

class ReferenceTTLCache:
    """Plain Python reference model for TTLCache behavior."""

    def __init__(self, maxsize, ttl, timer):
        self._maxsize = maxsize
        self._ttl = ttl
        self._timer = timer
        self._data = {}
        self._order = []
        self._expires = {}

    def _now(self):
        return self._timer()

    def __setitem__(self, key, value):
        if key in self._data:
            self._order.remove(key)
        self._order.append(key)
        if len(self._order) > self._maxsize:
            oldest = self._order.pop(0)
            del self._data[oldest]
            del self._expires[oldest]
        self._data[key] = value
        self._expires[key] = self._now() + self._ttl

    def __contains__(self, key):
        if key not in self._data:
            return False
        return self._now() <= self._expires[key]

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        if self._now() > self._expires[key]:
            raise KeyError(key)
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        del self._expires[key]
        self._order.remove(key)

    def __iter__(self):
        for key in self._order:
            if self._now() <= self._expires[key]:
                yield key

    def __len__(self):
        return sum((1 for key in self._order if key in self._data and self._now() <= self._expires[key]))

class FakeTimer:
    """Fake timer that returns a fixed value."""

    def __init__(self, value):
        self.value = value

    def __call__(self):
        return self.value

def prop_expire_boundary_consistency(r):
    """Items exactly at expiration boundary should be accessible via all methods."""
    seed = r.randint(0, 1000)
    random.seed(seed)
    maxsize = r.randint(2, 10)
    ttl = r.randint(1, 10)
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    for _ in range(10):
        key = f'key_{r.randint(0, 100)}'
        value = r.randint(0, 1000)
        cache[key] = value
    timer.value = ttl
    for key in list(cache.keys()):
        assert key in cache, f'Key {key} should be in cache at exact expiration'
        assert cache[key] == cache._data.get(key), f'Value mismatch for {key}'
    iter_keys = set(cache)
    for key in list(cache._data.keys()):
        assert key in iter_keys, f'Key {key} should be in iteration at exact expiration'

def prop_contains_getitem_agree_at_boundary(r):
    """__contains__ and __getitem__ must agree at expiration boundary."""
    seed = r.randint(0, 1000)
    random.seed(seed)
    maxsize = r.randint(2, 10)
    ttl = r.randint(1, 10)
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    for _ in range(20):
        key = f'key_{r.randint(0, 100)}'
        value = r.randint(0, 1000)
        cache[key] = value
    timer.value = ttl
    for key in list(cache._data.keys()):
        in_cache = key in cache
        try:
            _ = cache[key]
            reachable = True
        except KeyError:
            reachable = False
        assert in_cache == reachable, f'At exact expiration: in_cache={in_cache}, reachable={reachable}'

def prop_delitem_respects_exact_boundary(r):
    """__delitem__ should succeed for items at exact expiration boundary."""
    seed = r.randint(0, 1000)
    random.seed(seed)
    maxsize = r.randint(2, 10)
    ttl = r.randint(1, 10)
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    key = 'test_key'
    value = 42
    cache[key] = value
    timer.value = ttl
    assert key in cache
    del cache[key]
    assert key not in cache

def prop_iter_at_exact_boundary(r):
    """Iteration should include items at exact expiration boundary."""
    seed = r.randint(0, 1000)
    random.seed(seed)
    maxsize = r.randint(2, 10)
    ttl = r.randint(1, 10)
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    for i in range(5):
        cache[f'item_{i}'] = i
    timer.value = ttl
    iter_keys = set(cache)
    for i in range(5):
        key = f'item_{i}'
        assert key in iter_keys, f'item_{i} should be in iteration at exact expiration'

def prop_expire_removes_at_exact_boundary(r):
    """expire() should remove items exactly at expiration."""
    seed = r.randint(0, 1000)
    random.seed(seed)
    maxsize = r.randint(2, 10)
    ttl = r.randint(1, 10)
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    for i in range(5):
        cache[f'item_{i}'] = i
    timer.value = ttl
    expired = list(cache.expire())
    assert len(expired) == 5, f'Should expire all 5 items at exact boundary, got {len(expired)}'

def prop_getitem_at_boundary_not_expired(r):
    """Items at exact expiration should not be considered expired."""
    seed = r.randint(0, 1000)
    random.seed(seed)
    maxsize = r.randint(2, 10)
    ttl = r.randint(1, 10)
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    key = 'boundary_key'
    value = 123
    cache[key] = value
    timer.value = ttl
    assert key in cache
    assert cache[key] == value

def test_contains_vs_getitem_boundary():
    """__contains__ and __getitem__ must agree at boundary."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=5, ttl=10, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    timer.value = 10
    for key in ['a', 'b', 'c']:
        in_cache = key in cache
        try:
            _ = cache[key]
            reachable = True
        except KeyError:
            reachable = False
        assert in_cache == reachable, f'Boundary: {key}: in_cache={in_cache}, reachable={reachable}'
