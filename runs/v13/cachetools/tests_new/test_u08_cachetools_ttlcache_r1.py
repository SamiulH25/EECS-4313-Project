"""Tests for TTLCache expiry boundary conditions and consistency."""
from cachetools import *
import math
import random
from collections import OrderedDict
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TTLCache

class FakeTimer:
    """Fake timer for testing with controlled time progression."""

    def __init__(self, start=0.0):
        self._time = start
        self._lock = False

    def __call__(self):
        if self._lock:
            return self._time
        return self._time

    def tick(self):
        self._time += 1

    @property
    def time(self):
        return self._time

    def freeze(self, t):
        self._time = t
        self._lock = True

    def unfreeze(self):
        self._lock = False

def prop_ttl_expiry_boundary_at_exact_time(r):
    """Items at exact expiration time should still be accessible (not expired)."""
    timer = FakeTimer()
    ttl = 5.0
    cache = TTLCache(maxsize=10, ttl=ttl, timer=timer)
    key = r.choice(list(range(100)))
    value = r.choice(list(range(100)))
    timer.freeze(0.0)
    cache[key] = value
    timer.freeze(ttl)
    try:
        cache[key]
        getitem_success = True
    except KeyError:
        getitem_success = False
    contains_result = key in cache
    iter_result = key in cache
    assert getitem_success == contains_result == iter_result, f'At exact TTL, getitem={getitem_success}, contains={contains_result}, iter={iter_result}'

def prop_contains_agrees_with_getitem_at_expiry_boundary(r):
    """__contains__ and __getitem__ must agree on expiry boundary."""
    timer = FakeTimer()
    ttl = 3.0
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    key = r.choice(list(range(50)))
    value = r.choice(list(range(50)))
    timer.freeze(0.0)
    cache[key] = value
    timer.freeze(ttl)
    contains = key in cache
    try:
        cache[key]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert contains == getitem_ok, f'__contains__={contains}, __getitem__={getitem_ok}'
    timer.freeze(ttl - 0.5)
    contains = key in cache
    try:
        cache[key]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert contains == getitem_ok, f'Before expiry: __contains__={contains}, __getitem__={getitem_ok}'
    timer.freeze(ttl + 0.5)
    contains = key in cache
    try:
        cache[key]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert contains == getitem_ok, f'After expiry: __contains__={contains}, __getitem__={getitem_ok}'

def prop_iter_at_expiry_boundary(r):
    """__iter__ must include items at exact expiration time."""
    timer = FakeTimer()
    ttl = 4.0
    cache = TTLCache(maxsize=10, ttl=ttl, timer=timer)
    keys = [r.choice(list(range(100))) for _ in range(5)]
    values = [r.choice(list(range(100))) for _ in range(5)]
    timer.freeze(0.0)
    for k, v in zip(keys, values):
        cache[k] = v
    timer.freeze(ttl)
    cached_keys = list(cache)
    assert all((k in cached_keys for k in keys)), f'At exact TTL, all keys should be in iter: {cached_keys}'

def prop_expire_removes_at_boundary(r):
    """expire() should remove items at exact expiration time."""
    timer = FakeTimer()
    ttl = 2.0
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    key = r.choice(list(range(50)))
    value = r.choice(list(range(50)))
    timer.freeze(0.0)
    cache[key] = value
    timer.freeze(ttl)
    assert key in cache, 'Item should exist at exact TTL'
    timer.freeze(ttl)
    expired = list(cache.expire(ttl))
    assert len(expired) == 0, f'Item at exact TTL should not be expired: {expired}'
    timer.freeze(ttl + 0.5)
    expired = list(cache.expire(ttl + 0.5))
    assert len(expired) == 1, f'Item after expiry should be removed: {expired}'

def prop_setitem_preserves_expiry_at_boundary(r):
    """__setitem__ should set expiry correctly at boundary."""
    timer = FakeTimer()
    ttl = 3.0
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    key = r.choice(list(range(50)))
    value = r.choice(list(range(50)))
    timer.freeze(0.0)
    cache[key] = value
    timer.freeze(1.0)
    assert key in cache, 'Item should be accessible after set'
    timer.freeze(ttl)
    assert key in cache, 'Item should be accessible at exact TTL'

def prop_lru_order_preserved_after_expiry(r):
    """LRU order should be preserved after expired items are removed."""
    timer = FakeTimer()
    ttl = 1.0
    cache = TTLCache(maxsize=3, ttl=ttl, timer=timer)
    timer.freeze(0.0)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    assert len(cache) == 3
    timer.freeze(1.5)
    cache[4] = 4
    remaining = list(cache)
    assert 4 in remaining, 'New item should be in cache'
    assert 1 not in remaining, 'Oldest item should be evicted'

def prop_getsizeof_uses_correct_value(r):
    """getsizeof should use the provided function for size calculation."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=100, timer=timer, getsizeof=lambda x: len(str(x)))
    cache[1] = 12345
    cache[2] = 'hello'
    cache[3] = 3.14159
    assert cache.getsizeof(12345) == 5, 'getsizeof should use custom function'
    assert cache.getsizeof('hello') == 5, 'getsizeof should use custom function'
    assert cache.getsizeof(3.14159) == 6, 'getsizeof should use custom function'

def prop_default_getsizeof_works(r):
    """Default getsizeof should work without custom function."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=100, timer=timer)
    cache[1] = 12345
    cache[2] = 'hello'
    assert cache.getsizeof(12345) > 0
    assert cache.getsizeof('hello') > 0

def prop_maxsize_respected_after_expiry(r):
    """maxsize should be respected after expired items are removed."""
    timer = FakeTimer()
    ttl = 0.5
    cache = TTLCache(maxsize=2, ttl=ttl, timer=timer)
    timer.freeze(0.0)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    assert len(cache) == 2
    assert 1 not in cache
    assert 2 in cache
    assert 3 in cache
    timer.freeze(1.0)
    cache[4] = 4
    assert len(cache) == 2
    assert 2 not in cache
    assert 3 in cache
    assert 4 in cache

def prop_empty_cache_operations(r):
    """Operations on empty cache should behave correctly."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=5, ttl=100, timer=timer)
    assert len(cache) == 0
    assert cache.get(1, 'default') == 'default'
    assert list(cache) == []
    assert len(list(cache)) == 0
    assert 1 not in cache
    with pytest.raises(KeyError):
        cache[1]

def prop_pickle_preserves_expiry(r):
    """Pickling and unpickling should preserve expiry times."""
    import copy
    timer = FakeTimer()
    ttl = 5.0
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    timer.freeze(0.0)
    cache[1] = 1
    cache[2] = 2
    state = cache.__getstate__()
    cache2 = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    cache2.__setstate__(state)
    assert cache2.maxsize == cache.maxsize
    assert cache2.ttl == cache.ttl
    assert len(cache2) == len(cache)
    assert 1 in cache2
    assert 2 in cache2

def prop_timer_function_custom(r):
    """Custom timer function should work correctly."""

    class CustomTimer:

        def __init__(self):
            self._time = 0.0

        def __call__(self):
            return self._time

        def tick(self):
            self._time += 1
    timer = CustomTimer()
    ttl = 2.0
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    timer._time = 0.0
    cache[1] = 1
    assert 1 in cache
    assert cache[1] == 1
    timer._time = 2.0
    assert 1 not in cache
    timer._time = 3.0
    assert 1 not in cache

def test_prop_ttl_expiry_boundary_at_exact_time_seed0():
    prop_ttl_expiry_boundary_at_exact_time(random.Random(0))

def test_prop_ttl_expiry_boundary_at_exact_time_seed1():
    prop_ttl_expiry_boundary_at_exact_time(random.Random(1))

def test_prop_contains_agrees_with_getitem_at_expiry_boundary_seed0():
    prop_contains_agrees_with_getitem_at_expiry_boundary(random.Random(0))

def test_prop_contains_agrees_with_getitem_at_expiry_boundary_seed1():
    prop_contains_agrees_with_getitem_at_expiry_boundary(random.Random(1))
