"""Tests for TTLCache TTL and expiry boundary behavior."""
from cachetools import *
import collections
import random
import time
from datetime import datetime, timedelta
from hypothesis import given, settings, strategies as st
import pytest
from cachetools import TTLCache

class FakeTimer:
    """Fake timer for testing without real time dependencies."""

    def __init__(self, start=0.0):
        self._time = start
        self._lock = False

    def __enter__(self):
        self._lock = True
        return self._time

    def __exit__(self, *args):
        self._lock = False

    def __call__(self):
        return self._time

    def advance(self, delta=0.001):
        self._time += delta

class FakeTimerMonotonic:
    """Fake monotonic timer."""

    def __init__(self, start=0.0):
        self._time = start

    def __call__(self):
        return self._time

    def advance(self, delta=0.001):
        self._time += delta

def prop_ttl_boundary_consistency(r):
    """Property: item at exact TTL boundary should be treated consistently across all methods."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    assert 'a' in cache
    assert 'b' in cache
    assert 'c' in cache
    timer.advance(1.0)
    contains_a = 'a' in cache
    try:
        cache['a']
        getitem_a = True
    except KeyError:
        getitem_a = False
    assert contains_a == getitem_a, f'Contains and getitem disagree at boundary: contains={contains_a}, getitem={getitem_a}'
    timer.advance(0.001)
    contains_a = 'a' in cache
    try:
        cache['a']
        getitem_a = True
    except KeyError:
        getitem_a = False
    assert contains_a == getitem_a == False, f'After expiry, contains={contains_a}, getitem={getitem_a}'

def prop_expire_consistency_with_contains(r):
    """Property: expire() should remove items that __contains__ says are expired."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    for i in range(5):
        cache[f'key{i}'] = i
    assert len(list(cache)) == 5
    timer.advance(1.0)
    expired = list(cache.expire(timer()))
    for key in ['key0', 'key1', 'key2', 'key3', 'key4']:
        in_cache = key in cache
        try:
            cache[key]
            reachable = True
        except KeyError:
            reachable = False
        assert in_cache == reachable, f'key={key}: contains={in_cache}, reachable={reachable}'
    timer.advance(0.001)
    expired = list(cache.expire(timer()))
    assert len(expired) == 5, f'All 5 items should be expired, got {len(expired)}'

def prop_iter_expiration_boundary(r):
    """Property: iteration should not yield expired items."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    for i in range(10):
        cache[f'key{i}'] = i
    assert list(cache) == [f'key{i}' for i in range(10)]
    timer.advance(1.0)
    keys = list(cache)
    for key in keys:
        in_cache = key in cache
        try:
            cache[key]
            reachable = True
        except KeyError:
            reachable = False
        assert in_cache == reachable, f'Iteration yields key={key} but contains disagrees'
    timer.advance(0.001)
    keys = list(cache)
    assert len(keys) == 0, f'Iteration should yield no expired items, got {keys}'

def prop_setitem_expiration_calculation(r):
    """Property: item expiration time should be timer() + ttl."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=2.5, timer=timer)
    cache['test'] = 'value'
    timer.advance(2.49)
    assert 'test' in cache, 'Item should exist at 2.49'
    timer.advance(0.01)
    contains = 'test' in cache
    try:
        cache['test']
        reachable = True
    except KeyError:
        reachable = False
    assert contains == reachable
    timer.advance(0.01)
    assert 'test' not in cache, 'Item should be expired at 2.51'

def prop_contains_vs_getitem_agreement(r):
    """Property: __contains__ and __getitem__ should agree on item validity."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    for i in range(100):
        cache[f'key{i}'] = i
    test_times = [0.0, 0.5, 1.0, 1.0001, 2.0]
    for t in test_times:
        timer._time = t
        for i in range(100):
            key = f'key{i}'
            in_cache = key in cache
            try:
                cache[key]
                reachable = True
            except KeyError:
                reachable = False
            assert in_cache == reachable, f'Time {t}, key {key}: contains={in_cache}, getitem={reachable}'

def prop_expire_removes_all_expired(r):
    """Property: expire() removes all items past their TTL."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=0.5, timer=timer)
    for i in range(10):
        cache[f'key{i}'] = i
    timer.advance(1.0)
    expired = list(cache.expire(timer()))
    assert len(expired) == 10, f'All 10 items should be expired, got {len(expired)}'
    assert len(cache) == 0

def prop_empty_cache_behavior(r):
    """Property: empty cache behaves correctly."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    assert len(cache) == 0
    assert list(cache) == []
    assert 'nonexistent' not in cache
    with pytest.raises(KeyError):
        cache['nonexistent']
    with pytest.raises(KeyError):
        del cache['nonexistent']
    assert list(cache.expire(None)) == []
    with pytest.raises(KeyError):
        cache.popitem()

def prop_iter_empty_cache(r):
    """Property: iteration over empty cache yields nothing."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    assert list(cache) == []
    cache['a'] = 1
    timer.advance(2.0)
    assert list(cache) == []

def prop_expire_with_explicit_time(r):
    """Property: expire() with explicit time removes items expired by that time."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    for i in range(5):
        cache[f'key{i}'] = i
    expired = list(cache.expire(0.5))
    assert len(expired) == 5, f'All 5 items should be expired at time 0.5, got {len(expired)}'
    assert len(cache) == 0

def prop_mixed_expiry_behavior(r):
    """Property: items with different TTLs expire at different times."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    cache['short'] = 1
    cache['long'] = 2
    timer.advance(0.5)
    assert 'short' in cache
    assert 'long' in cache
    timer.advance(0.5)
    contains_short = 'short' in cache
    contains_long = 'long' in cache
    assert contains_short == False, 'short should be expired at 1.0'
    assert contains_long == True, 'long should still exist at 1.0'

def prop_cache_size_tracking(r):
    """Property: cache size tracking works correctly with TTL."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=3, ttl=1.0, timer=timer)
    assert cache.currsize() == 0
    cache['a'] = 1
    assert cache.currsize() == 1
    cache['b'] = 2
    assert cache.currsize() == 2
    cache['c'] = 3
    assert cache.currsize() == 3
    cache['d'] = 4
    assert cache.currsize() == 3
    assert 'a' not in cache
    assert 'b' in cache
    assert 'c' in cache
    assert 'd' in cache

def prop_ttl_property_returns_correct_value(r):
    """Property: ttl property returns the configured TTL."""
    cache = TTLCache(maxsize=10, ttl=42.0, timer=time.monotonic)
    assert cache.ttl == 42.0
    cache = TTLCache(maxsize=10, ttl=timedelta(hours=1), timer=datetime.now)
    assert cache.ttl == timedelta(hours=1)

def prop_getitem_with_custom_getitem(r):
    """Property: custom getitem function is called."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    custom_values = {}

    def custom_getitem(self, key):
        if key in custom_values:
            return custom_values[key]
        raise KeyError(key)
    cache['a'] = 1
    custom_values['a'] = 100
    assert cache['a'] == 100

def prop_pickle_unpickle_preserves_state(r):
    """Property: pickle/unpickle preserves cache state."""
    import pickle
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    state = pickle.dumps(cache)
    restored = pickle.loads(state)
    assert len(restored) == 2
    assert restored['a'] == 1
    assert restored['b'] == 2
    assert restored.ttl == 1.0

def prop_clear_resets_cache(r):
    """Property: clear() resets cache to empty state."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=timer)
    for i in range(10):
        cache[f'key{i}'] = i
    assert len(cache) == 10
    cache.clear()
    assert len(cache) == 0
    assert list(cache) == []
    assert 'key0' not in cache

def prop_popitem_removes_lru(r):
    """Property: popitem() removes least recently used item."""
    timer = FakeTimerMonotonic(0.0)
    cache = TTLCache(maxsize=3, ttl=100.0, timer=timer)
    cache['first'] = 1
    cache['second'] = 2
    cache['third'] = 3
    key, value = cache.popitem()
    assert key == 'first', f"Expected 'first' (LRU), got {key}"
    assert value == 1
    key, value = cache.popitem()
    assert key == 'second', f"Expected 'second', got {key}"
    assert value == 2
    key, value = cache.popitem()
    assert key == 'third', f"Expected 'third', got {key}"
    assert value == 3
    assert len(cache) == 0

def test_prop_ttl_boundary_consistency_seed0():
    prop_ttl_boundary_consistency(random.Random(0))

def test_prop_ttl_boundary_consistency_seed1():
    prop_ttl_boundary_consistency(random.Random(1))

def test_prop_setitem_expiration_calculation_seed0():
    prop_setitem_expiration_calculation(random.Random(0))

def test_prop_setitem_expiration_calculation_seed1():
    prop_setitem_expiration_calculation(random.Random(1))
