"""Tests for TLRUCache focusing on boundary conditions and consistency."""
from cachetools import TLRUCache
from cachetools import *
import pytest
from hypothesis import given, strategies as st
import random
import collections
import heapq
import time

def make_timer(start=0):
    """A simple timer that returns elapsed time from start."""
    t = [start]

    def timer():
        return t[0]

    def timer_getter():
        return t[0]

    def timer_setter(value):
        t[0] = value
    return (timer, timer_getter, timer_setter)

def make_ttu_constant(ttu_seconds):
    """Return a ttu function that returns now + ttu_seconds."""

    def ttu(_key, value, now):
        return now + ttu_seconds
    return ttu

class FakeTimer:
    """Fake timer for testing with controlled time."""

    def __init__(self, start=0):
        self._time = start

    def __call__(self):
        return self._time

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def __iter__(self):
        return iter([self])

    def __next__(self):
        return self

class FakeTimerContext:
    """Context manager that yields a timer value."""

    def __init__(self, timer, value):
        self.timer = timer
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

class ReferenceTLRUCache:
    """A simple reference implementation for testing."""

    def __init__(self, maxsize, ttu, timer):
        self.maxsize = maxsize
        self.items = {}
        self.order = []
        self.timer = timer
        self.ttu = ttu
        self._heap = []

    def _ttu_value(self, key, value, now):
        return self.ttu(key, value, now)

    def _expires(self, key, value, now):
        return self._ttu_value(key, value, now)

    def __setitem__(self, key, value):
        now = self.timer()
        expires = self._expires(key, value, now)
        if now > expires:
            return
        if key in self.items:
            self.order.remove(key)
        self.items[key] = {'value': value, 'expires': expires, 'removed': False}
        self.order.append(key)
        heapq.heappush(self._heap, (expires, key))

    def __getitem__(self, key):
        if key not in self.items:
            raise KeyError(key)
        item = self.items[key]
        if self.timer() > item['expires']:
            raise KeyError(key)
        self.order.remove(key)
        self.order.append(key)
        return item['value']

    def __contains__(self, key):
        if key not in self.items:
            return False
        item = self.items[key]
        return self.timer() <= item['expires']

    def __delitem__(self, key):
        if key not in self.items:
            raise KeyError(key)
        item = self.items[key]
        if self.timer() > item['expires']:
            raise KeyError(key)
        del self.items[key]
        self.order.remove(key)

    def __iter__(self):
        for key in self.order:
            item = self.items[key]
            if not item['removed'] and self.timer() < item['expires']:
                yield key

    def expire(self, time=None):
        if time is None:
            time = self.timer()
        expired = []
        for key in list(self.items.keys()):
            item = self.items[key]
            if self.timer() >= item['expires'] and (not item['removed']):
                expired.append((key, item['value']))
                del self.items[key]
                self.order.remove(key)
        return expired

    def popitem(self):
        if not self.items:
            raise KeyError('%s is empty' % type(self).__name__)
        key = next(iter(self.items))
        return (key, self.pop(key))

    def pop(self, key, default=None):
        try:
            value = self.__getitem__(key)
            del self[key]
            return value
        except KeyError:
            if default is not None:
                return default
            raise

    def clear(self):
        self.items.clear()
        self.order.clear()
        self._heap.clear()

def prop_contains_and_getitem_consistent_at_expiry_boundary(r):
    """Items at exact expiry time should be consistent between __contains__ and __getitem__."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, timer_getter, timer_setter = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for i, key in enumerate(keys):
        cache[key] = values[i]
    timer_setter(10)
    for key in keys:
        in_cache = key in cache
        try:
            cache[key]
            getitem_ok = True
        except KeyError:
            getitem_ok = False
        assert in_cache == getitem_ok, f"Key '{key}' at exact expiry: __contains__={in_cache}, __getitem__={getitem_ok}, timer={timer_getter()}"

def prop_setitem_skips_already_expired_items(r):
    """Items that are already expired at insertion time should be skipped."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=5)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    timer._time = 10
    for key, value in zip(keys, values):
        cache[key] = value
    assert len(cache) == 0, f'Expected empty cache, got {len(cache)} items'

def prop_iter_handles_removed_items_correctly(r):
    """Iterator should not yield items that are both expired and removed."""
    cache_size = r.randint(2, 6)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    timer._time = 10
    items = list(cache)
    assert len(items) == cache_size, f'Expected {cache_size} items, got {len(items)}'
    timer._time = 11
    items = list(cache)
    assert len(items) == 0, f'Expected 0 items after expiry, got {len(items)}'

def prop_expire_removes_at_exact_boundary(r):
    """expire() should remove items that have expired (timer >= expires)."""
    cache_size = r.randint(2, 6)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    timer._time = 10
    expired = cache.expire()
    assert len(expired) == cache_size, f'Expected {cache_size} expired, got {len(expired)}'
    assert len(cache) == 0, f'Expected empty cache after expire, got {len(cache)}'

def prop_getitem_consistency_at_expiry_boundary(r):
    """__getitem__ and __contains__ should agree at expiry boundary."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, timer_getter, timer_setter = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    timer_setter(10)
    for key in keys:
        in_cache = key in cache
        try:
            cache[key]
            got_value = True
        except KeyError:
            got_value = False
        assert in_cache == got_value, f"Key '{key}': __contains__={in_cache}, __getitem__={got_value}, timer={timer_getter()}"
    timer_setter(9)
    for key in keys:
        in_cache = key in cache
        try:
            cache[key]
            got_value = True
        except KeyError:
            got_value = False
        assert in_cache == got_value, f"Key '{key}' before expiry: __contains__={in_cache}, __getitem__={got_value}, timer={timer_getter()}"
    timer_setter(11)
    for key in keys:
        in_cache = key in cache
        try:
            cache[key]
            got_value = True
        except KeyError:
            got_value = False
        assert in_cache == got_value, f"Key '{key}' after expiry: __contains__={in_cache}, __getitem__={got_value}, timer={timer_getter()}"

def prop_delitem_raises_on_expired_item(r):
    """__delitem__ should raise KeyError on expired items."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    timer._time = 10
    for key in keys:
        with pytest.raises(KeyError):
            del cache[key]

def prop_setitem_at_boundary_includes_item(r):
    """Items inserted at exact expiry boundary should be included."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, timer_getter, timer_setter = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    timer_setter(10)
    cache[keys[0]] = values[0]
    assert len(cache) == 1, f'Expected 1 item at exact expiry, got {len(cache)}'
    assert keys[0] in cache
    assert cache[keys[0]] == values[0]

def prop_len_and_items_agree_after_operations(r):
    """len() and list() should always agree on cache state."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    assert len(cache) == len(list(cache)), 'len() and list() should agree after insert'
    for key in keys:
        _ = cache[key]
    assert len(cache) == len(list(cache)), 'len() and list() should agree after access'
    for key in keys:
        del cache[key]
    assert len(cache) == len(list(cache)), 'len() and list() should agree after delete'

def prop_popitem_at_expiry_boundary(r):
    """popitem() should work correctly at expiry boundary."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    timer._time = 10
    result = cache.popitem()
    assert result[0] in keys
    assert result[1] in values

def prop_contains_and_getitem_agree_on_expired_items(r):
    """__contains__ and __getitem__ should agree on expired items."""
    cache_size = r.randint(1, 5)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, timer_getter, timer_setter = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    for test_time in [5, 9, 10, 11, 15]:
        timer_setter(test_time)
        for key in keys:
            in_cache = key in cache
            try:
                cache[key]
                got_value = True
            except KeyError:
                got_value = False
            assert in_cache == got_value, f"Key '{key}' at time {test_time}: __contains__={in_cache}, __getitem__={got_value}"

def prop_iter_includes_only_valid_items(r):
    """Iterator should only yield valid (not expired, not removed) items."""
    cache_size = r.randint(2, 6)
    keys = [f'key{i}' for i in range(cache_size)]
    values = [r.randint(1, 100) for _ in range(cache_size)]
    timer, _, _ = make_timer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=cache_size, ttu=ttu, timer=timer)
    for key, value in zip(keys, values):
        cache[key] = value
    timer._time = 5
    items = list(cache)
    assert len(items) == cache_size
    timer._time = 10
    items = list(cache)
    assert len(items) == cache_size
    timer._time = 11
    items = list(cache)
    assert len(items) == 0

def test_expire_with_explicit_time():
    """expire() with explicit time should remove items expired by that time."""
    timer = FakeTimer(start=0)
    ttu = make_ttu_constant(ttu_seconds=10)
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    expired = cache.expire(5)
    assert len(expired) == 0
    expired = cache.expire(10)
    assert len(expired) == 2

def test_prop_contains_and_getitem_consistent_at_expiry_boundary_seed0():
    prop_contains_and_getitem_consistent_at_expiry_boundary(random.Random(0))

def test_prop_contains_and_getitem_consistent_at_expiry_boundary_seed1():
    prop_contains_and_getitem_consistent_at_expiry_boundary(random.Random(1))

def test_prop_getitem_consistency_at_expiry_boundary_seed0():
    prop_getitem_consistency_at_expiry_boundary(random.Random(0))

def test_prop_getitem_consistency_at_expiry_boundary_seed1():
    prop_getitem_consistency_at_expiry_boundary(random.Random(1))

def test_prop_contains_and_getitem_agree_on_expired_items_seed0():
    prop_contains_and_getitem_agree_on_expired_items(random.Random(0))

def test_prop_contains_and_getitem_agree_on_expired_items_seed1():
    prop_contains_and_getitem_agree_on_expired_items(random.Random(1))
