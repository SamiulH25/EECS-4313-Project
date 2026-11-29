"""Tests for TTLCache expiration boundary and consistency."""
from cachetools import *
import math
import random
from collections import OrderedDict
from cachetools import TTLCache

class Timer:
    """Fake timer for testing."""

    def __init__(self, start=0, auto=False):
        self.time = start
        self.auto = auto

    def __call__(self):
        if self.auto:
            self.time += 1
        return self.time

    def tick(self):
        self.time += 1

    def reset(self):
        self.time = self.start

class ReferenceTTLCache:
    """Reference implementation for testing."""

    def __init__(self, maxsize, ttl, timer):
        self.maxsize = maxsize
        self.ttl = ttl
        self.timer = timer
        self._data = OrderedDict()
        self._expires = {}
        self._access_order = []

    def _now(self):
        return self.timer()

    def _set(self, key, value):
        self._data[key] = value
        self._expires[key] = self._now() + self.ttl
        self._access_order.append(key)

    def _get(self, key):
        if key in self._data:
            self._access_order.append(key)
            return self._data[key]
        raise KeyError(key)

    def _check_expired(self):
        now = self._now()
        expired = []
        for key in list(self._data.keys()):
            if now >= self._expires[key]:
                expired.append(key)
                del self._data[key]
                del self._expires[key]
        return expired

    def __contains__(self, key):
        now = self._now()
        if key not in self._data:
            return False
        return now < self._expires[key]

    def __getitem__(self, key):
        now = self._now()
        if key not in self._data:
            raise KeyError(key)
        if now >= self._expires[key]:
            raise KeyError(key)
        return self._data[key]

    def __delitem__(self, key):
        if key in self._data:
            del self._data[key]
            del self._expires[key]
        else:
            raise KeyError(key)

    def __iter__(self):
        now = self._now()
        for key in list(self._data.keys()):
            if now < self._expires[key]:
                yield key

    def __setitem__(self, key, value):
        self._set(key, value)

    def expire(self, time=None):
        if time is None:
            time = self._now()
        expired = []
        for key in list(self._data.keys()):
            if time >= self._expires[key]:
                expired.append(key)
                del self._data[key]
                del self._expires[key]
        return expired

    def __len__(self):
        return len(self._data)

def prop_contains_boundary_consistency(r):
    """Items should be in cache at exactly their expiration time, not after."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    key = r.randint(0, 100)
    value = r.randint(0, 100)
    cache[key] = value
    assert key in cache, 'Item should be in cache at insertion time'
    timer.time = ttl
    assert key in cache, f'Item should be in cache at exact expiration time (timer={timer.time})'
    timer.time = ttl + 1
    assert key not in cache, f'Item should NOT be in cache after expiration (timer={timer.time})'

def prop_getitem_contains_consistency(r):
    """__getitem__ and __contains__ should agree on item existence."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    for _ in range(50):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
        for offset in [0, ttl, ttl + 1, ttl + 10]:
            timer.time = offset
            in_cache = key in cache
            try:
                _ = cache[key]
            except KeyError:
                accessible = False
            else:
                accessible = True
            assert in_cache == accessible, f'__contains__ and __getitem__ disagree at timer={offset}: contains={in_cache}, getitem_accessible={accessible}'

def prop_expire_consistency(r):
    """expire() should remove items that are not in cache."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    for _ in range(30):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
    timer.time = ttl + 100
    expired = list(cache.expire())
    for k, _ in expired:
        assert k not in cache, f'Expired item {k} should not be in cache'

def prop_iter_contains_consistency(r):
    """__iter__ should only yield items that are in cache."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    for _ in range(30):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
    for offset in [0, ttl, ttl + 1, ttl + 10]:
        timer.time = offset
        items = list(cache)
        for item in items:
            assert item in cache, f'Item {item} in iteration should be in cache'

def prop_iter_no_expired(r):
    """__iter__ should not yield expired items."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    for _ in range(30):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
    timer.time = ttl + 100
    items = list(cache)
    assert len(items) == 0, f'Iteration should yield no items after expiration, got {items}'

def prop_setitem_respects_expiry(r):
    """__setitem__ should update expiration time correctly."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    key = r.randint(0, 100)
    value = r.randint(0, 100)
    cache[key] = value
    expires_at = timer.time + ttl
    timer.time = expires_at
    assert key in cache, 'Item should be in cache at exact expiration'
    timer.time = expires_at + 1
    assert key not in cache, 'Item should not be in cache after expiration'

def prop_contains_equals_boundary(r):
    """Test that __contains__ uses correct boundary (<= vs <)."""
    ttl = r.randint(1, 10)
    timer = Timer(start=0)
    cache = TTLCache(maxsize=100, ttl=ttl, timer=timer)
    key = r.randint(0, 100)
    cache[key] = r.randint(0, 100)
    timer.time = ttl
    assert key in cache, f'Item should be in cache at exact TTL boundary (timer={ttl})'
    timer.time = ttl + 1
    assert key not in cache, f'Item should not be in cache one past TTL (timer={ttl + 1})'

def test_prop_getitem_contains_consistency_seed0():
    prop_getitem_contains_consistency(random.Random(0))

def test_prop_getitem_contains_consistency_seed1():
    prop_getitem_contains_consistency(random.Random(1))
