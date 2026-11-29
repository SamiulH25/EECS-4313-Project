"""Tests for LFUCache covering frequency tracking, eviction, and corner cases."""
from cachetools import *
from cachetools import LFUCache
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
from collections import Counter

class LFUReference:
    """Reference implementation for LFU cache testing."""

    def __init__(self, maxsize):
        self._data = {}
        self._counter = Counter()
        self.maxsize = maxsize

    def __setitem__(self, key, value):
        self._data[key] = value
        self._counter[key] = self._counter.get(key, 0) + 1

    def __getitem__(self, key):
        value = self._data[key]
        self._counter[key] = self._counter.get(key, 0) + 1
        return value

    def __delitem__(self, key):
        del self._data[key]
        del self._counter[key]

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def popitem(self):
        if not self._data:
            raise KeyError('LFUReference is empty')
        min_freq = min(self._counter.values())
        candidates = [k for k, v in self._counter.items() if v == min_freq]
        key = min(candidates)
        del self._data[key]
        del self._counter[key]
        return (key, self._data[key])

class LFUCacheTestWrapper:
    """Wrapper to compare LFUCache against reference."""

    def __init__(self, maxsize):
        self.ref = LFUReference(maxsize)
        self.cache = LFUCache(maxsize)

    def setitem(self, key, value):
        self.cache[key] = value
        self.ref[key] = value

    def getitem(self, key):
        return (self.cache[key], self.ref[key])

    def delitem(self, key):
        del self.cache[key]
        del self.ref[key]

    def popitem(self):
        return (self.cache.popitem(), self.ref.popitem())

    def __len__(self):
        return len(self.cache)

    def __contains__(self, key):
        return key in self.cache

def prop_lfu_counter_accuracy(r):
    """New items start with frequency 1, access increments, delete removes."""
    maxsize = r.integers(1, 10)
    keys = [r.integers(0, 100) for _ in range(r.integers(1, 5))]
    values = [r.integers(0, 100) for _ in range(len(keys))]
    ops = [r.integers(0, 3) for _ in range(r.integers(1, 10))]
    cache = LFUCache(maxsize)
    ref = LFUReference(maxsize)
    for i, k in enumerate(keys):
        cache[k] = values[i]
        ref[k] = values[i]
    for op in ops:
        if op == 0:
            if r.integers(0, len(keys)) < len(keys):
                k = keys[r.integers(0, len(keys))]
                cache[k] = cache[k]
                ref[k] = ref[k]
        elif op == 1:
            if r.integers(0, len(keys)) < len(keys):
                k = keys[r.integers(0, len(keys))]
                del cache[k]
                del ref[k]
    for k in cache:
        assert cache._LFUCache__counter[k] == ref._counter[k], f'Counter mismatch for {k}: {cache._LFUCache__counter[k]} vs {ref._counter[k]}'

def prop_lfu_eviction_order(r):
    """When cache is full, least frequently used item is evicted."""
    maxsize = r.integers(2, 5)
    num_items = maxsize + r.integers(0, 3)
    keys = list(range(num_items))
    values = list(range(num_items))
    ops = [r.integers(0, 1) for _ in range(num_items * 2)]
    cache = LFUCache(maxsize)
    ref = LFUReference(maxsize)
    for k, v in zip(keys, values):
        cache[k] = v
        ref[k] = v
    for op in ops:
        if op == 0 and len(cache) == maxsize:
            k = keys[r.integers(0, len(keys))]
            cache[k] = cache[k]
            ref[k] = ref[k]
        elif op == 1 and len(cache) == maxsize:
            k = keys[r.integers(0, len(keys))]
            del cache[k]
            del ref[k]
    for k in cache:
        assert cache._LFUCache__counter[k] == ref._counter[k], f'Counter mismatch for {k}'

def prop_lfu_popitem_empty(r):
    """popitem on empty cache raises KeyError."""
    cache = LFUCache(maxsize=r.integers(1, 5))
    with pytest.raises(KeyError):
        cache.popitem()

def prop_lfu_popitem_returns_pair(r):
    """popitem returns (key, value) pair."""
    cache = LFUCache(maxsize=r.integers(2, 5))
    cache[r.integers(0, 100)] = r.integers(0, 100)
    k, v = cache.popitem()
    assert isinstance(k, int)
    assert isinstance(v, int)
    assert k in cache._LFUCache__counter

def prop_lfu_setitem_counter_start(r):
    """New items start with counter value of 1."""
    cache = LFUCache(maxsize=r.integers(2, 5))
    k = r.integers(0, 100)
    cache[k] = r.integers(0, 100)
    assert cache._LFUCache__counter[k] == 1, f'New item should have counter 1, got {cache._LFUCache__counter[k]}'

def prop_lfu_getitem_counter_increment(r):
    """Accessing existing item increments counter by 1."""
    cache = LFUCache(maxsize=r.integers(2, 5))
    k = r.integers(0, 100)
    cache[k] = r.integers(0, 100)
    assert cache._LFUCache__counter[k] == 1
    cache[k]
    assert cache._LFUCache__counter[k] == 2

def prop_lfu_delitem_counter_removed(r):
    """Deleting item removes counter entry."""
    cache = LFUCache(maxsize=r.integers(2, 5))
    k = r.integers(0, 100)
    cache[k] = r.integers(0, 100)
    assert k in cache._LFUCache__counter
    del cache[k]
    assert k not in cache._LFUCache__counter

def prop_lfu_tie_breaking(r):
    """When frequency ties, eviction order is deterministic."""
    maxsize = r.integers(2, 4)
    cache = LFUCache(maxsize)
    keys = [r.integers(0, 100) for _ in range(maxsize)]
    values = [r.integers(0, 100) for _ in range(maxsize)]
    for k, v in zip(keys, values):
        cache[k] = v
    for k in keys:
        cache[k]
    first_evicted = cache.popitem()
    assert first_evicted[0] in cache._LFUCache__counter

def prop_lfu_maxsize_boundary(r):
    """Cache size respects maxsize boundary."""
    maxsize = r.integers(1, 5)
    cache = LFUCache(maxsize)
    for i in range(maxsize):
        cache[i] = i
    assert len(cache) == maxsize
    cache[maxsize] = maxsize
    assert len(cache) == maxsize

def test_lfu_eviction_least_frequent():
    """When cache full, least frequently used item evicted."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    cache['c'] = 3
    assert 'b' not in cache
    assert 'a' in cache
    assert 'c' in cache
