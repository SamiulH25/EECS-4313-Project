"""Tests for TLRUCache focusing on boundary conditions and documented behavior."""
from cachetools import *
import math
import random
import time
from collections import OrderedDict
from cachetools import TLRUCache

class FakeTimer:
    """Fake timer for testing."""

    def __init__(self, start=0):
        self.time = start
        self._called = []

    def __call__(self):
        self._called.append(self.time)
        return self.time

    def tick(self, amount=1):
        self.time += amount

    def __enter__(self):
        self._entered = True
        return self

    def __exit__(self, *args):
        pass

class ReferenceCache:
    """Reference implementation for TLRUCache behavior."""

    def __init__(self, maxsize, ttu, timer):
        self.maxsize = maxsize
        self.items = OrderedDict()
        self.order = []
        self.timer = timer
        self.ttu = ttu
        self._heap = []

    def _heap_push(self, key, value, expires):
        import heapq
        item = (expires, len(self._heap), key, value)
        heapq.heappush(self._heap, item)

    def _heap_pop(self):
        import heapq
        if self._heap:
            return heapq.heappop(self._heap)
        return None

    def __setitem__(self, key, value):
        self.items[key] = {'value': value, 'expires': None, 'removed': False}
        self._heap_push(key, value, None)

    def __getitem__(self, key):
        if key in self.items:
            return self.items[key]['value']
        raise KeyError(key)

    def __delitem__(self, key):
        if key in self.items:
            del self.items[key]
            raise KeyError(key)
        raise KeyError(key)

    def __contains__(self, key):
        return key in self.items

    def __iter__(self):
        yield from self.items.keys()

    def __len__(self):
        return len(self.items)

    def clear(self):
        self.items.clear()
        self._heap.clear()

    def expire(self, time=None):
        expired = []
        cache_items = self.items.copy()
        for key, item in cache_items.items():
            if time is None:
                curr = self.timer()
            else:
                curr = time
            if curr >= item['expires']:
                expired.append((key, item['value']))
                del self.items[key]
        return expired

def prop_eviction_order_at_boundary(r):
    """Test that eviction order is consistent with LRU at boundary conditions."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 1000, timer=timer)
    keys = list(range(10))
    for k in keys:
        cache[k] = k * 2
    for k in reversed(keys[:3]):
        _ = cache[k]
    for i in range(4, 7):
        cache[i] = i * 2
    remaining = list(cache)
    expected = sorted([keys[i] for i in range(4, 7)])
    assert sorted(remaining) == expected, f'Expected {expected}, got {sorted(remaining)}'

def prop_expiry_boundary_consistency(r):
    """Test that __contains__, __getitem__, and __setitem__ agree at expiry boundary."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    key = 'test'
    cache[key] = 'value'
    timer.tick(5)
    contains_result = key in cache
    try:
        val = cache[key]
        getitem_result = True
    except KeyError:
        getitem_result = False
    assert contains_result == getitem_result, f'At boundary: contains={contains_result}, getitem={getitem_result}'

def prop_expiry_before_boundary(r):
    """Test that items are accessible before expiry."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    key = 'test'
    cache[key] = 'value'
    timer.tick(3)
    assert key in cache
    assert cache[key] == 'value'

def prop_expiry_after_boundary(r):
    """Test that items are expired after expiry time."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    key = 'test'
    cache[key] = 'value'
    timer.tick(6)
    assert key not in cache
    try:
        _ = cache[key]
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def prop_expire_method_boundary(r):
    """Test that expire() removes items at and after expiry."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    timer.tick(5)
    expired = list(cache.expire(0))
    assert len(expired) == 3, f'Expected 3 expired, got {len(expired)}'

def prop_setitem_at_boundary(r):
    """Test that __setitem__ works correctly at expiry boundary."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    timer.tick(5)
    cache['test'] = 'value'
    assert 'test' in cache
    assert cache['test'] == 'value'

def prop_delitem_at_boundary(r):
    """Test that __delitem__ works correctly at expiry boundary."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    cache['test'] = 'value'
    timer.tick(5)
    try:
        del cache['test']
    except KeyError:
        assert False, 'Should not raise KeyError at exact boundary'

def prop_iter_at_boundary(r):
    """Test that __iter__ yields items at expiry boundary."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    timer.tick(5)
    items = list(cache)
    assert len(items) == 0, f'Expected 0 items at expiry, got {items}'

def prop_maxsize_boundary(r):
    """Test behavior at maxsize boundary."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=2, ttu=lambda k, v, t: t + 1000, timer=timer)
    cache[1] = 1
    cache[2] = 2
    assert len(cache) == 2
    cache[3] = 3
    assert len(cache) == 2
    assert 1 not in cache
    assert 2 in cache
    assert 3 in cache

def prop_empty_cache_operations(r):
    """Test operations on empty cache."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1000, timer=timer)
    assert len(cache) == 0
    assert list(cache) == []
    try:
        cache.popitem()
        assert False, 'Should raise KeyError on empty cache'
    except KeyError:
        pass

def prop_expire_with_time_argument(r):
    """Test expire() with explicit time argument."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    expired = list(cache.expire(10))
    assert len(expired) == 2, f'Expected 2 expired, got {len(expired)}'

def prop_ttu_function_called_correctly(r):
    """Test that ttu function is called with correct arguments."""
    timer = FakeTimer(start=0)
    ttu_calls = []

    def tracking_ttu(key, value, time):
        ttu_calls.append((key, value, time))
        return time + 1000
    cache = TLRUCache(maxsize=10, ttu=tracking_ttu, timer=timer)
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    assert len(ttu_calls) == 2
    assert ttu_calls[0][0] == 'key1'
    assert ttu_calls[0][1] == 'value1'
    assert ttu_calls[0][2] == 0

def prop_timer_context_manager(r):
    """Test timer context manager behavior."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=timer)
    with timer:
        timer.tick()
    assert len(timer._called) > 0

def prop_clear_resets_state(r):
    """Test that clear() resets cache to initial state."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1000, timer=timer)
    cache[1] = 1
    cache[2] = 2
    cache.clear()
    assert len(cache) == 0
    assert list(cache) == []
    assert 1 not in cache
    assert 2 not in cache

def prop_get_default_on_missing(r):
    """Test get() with default on missing key."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1000, timer=timer)
    result = cache.get('missing', 'default')
    assert result == 'default'
    assert 'missing' not in cache

def prop_pop_with_default(r):
    """Test pop() with default on missing key."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1000, timer=timer)
    result = cache.pop('missing', 'default')
    assert result == 'default'

def prop_setdefault_on_existing(r):
    """Test setdefault() on existing key."""
    timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1000, timer=timer)
    cache['key'] = 'old'
    result = cache.setdefault('key', 'new')
    assert result == 'old'
    assert cache['key'] == 'old'

def test_prop_expiry_boundary_consistency_seed0():
    prop_expiry_boundary_consistency(random.Random(0))

def test_prop_expiry_boundary_consistency_seed1():
    prop_expiry_boundary_consistency(random.Random(1))

def test_prop_expire_with_time_argument_seed0():
    prop_expire_with_time_argument(random.Random(0))

def test_prop_expire_with_time_argument_seed1():
    prop_expire_with_time_argument(random.Random(1))
