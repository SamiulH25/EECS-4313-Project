"""Tests for LFUCache to expose injected bugs at risk points."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class _LFUReference:
    """Reference LFU implementation for differential testing."""

    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
        self._counter = Counter()
        self._maxsize = maxsize
        self._getsizeof = getsizeof

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._counter[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            self._counter[key] += 1
        else:
            self._counter[key] = 0
        self._data[key] = value
        self._evict_if_needed()

    def __delitem__(self, key):
        del self._data[key]
        self._counter.pop(key, None)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

    def __repr__(self):
        return f'LFUReference({self._data!r}, counter={self._counter!r})'

    def _evict_if_needed(self):
        while len(self._data) > self._maxsize:
            if not self._counter:
                key = next(iter(self._data))
            else:
                key, _ = self._counter.most_common()[-1]
            del self._data[key]
            self._counter.pop(key, None)

    def popitem(self):
        if not self._data:
            raise KeyError('LFUReference is empty')
        key, _ = self._counter.most_common()[-1]
        value = self._data.pop(key)
        self._counter.pop(key, None)
        return (key, value)

class _LFUReferenceFull:
    """Full reference implementation with all Cache methods."""

    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
        self._counter = Counter()
        self._maxsize = maxsize
        self._getsizeof = getsizeof

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._counter[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            self._counter[key] += 1
        else:
            self._counter[key] = 0
        self._data[key] = value
        self._evict_if_needed()

    def __delitem__(self, key):
        del self._data[key]
        self._counter.pop(key, None)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

    def _evict_if_needed(self):
        while len(self._data) > self._maxsize:
            if not self._counter:
                key = next(iter(self._data))
            else:
                key, _ = self._counter.most_common()[-1]
            del self._data[key]
            self._counter.pop(key, None)

    def popitem(self):
        if not self._data:
            raise KeyError('LFUReferenceFull is empty')
        key, _ = self._counter.most_common()[-1]
        value = self._data.pop(key)
        self._counter.pop(key, None)
        return (key, value)

def _make_ref(maxsize, getsizeof=None):
    return _LFUReferenceFull(maxsize, getsizeof)

def test_lfu_popitem_with_different_frequencies():
    """Test popitem evicts truly least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[1]
    cache[1]
    cache[1]
    cache[2]
    key, val = cache.popitem()
    assert key == 3

def test_lfu_popitem_multiple_items_different_counts():
    """Test popitem with items having different access counts."""
    cache = LFUCache(maxsize=4)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[4] = 4
    cache[1]
    cache[1]
    cache[1]
    cache[2]
    cache[2]
    key, _ = cache.popitem()
    assert key in (3, 4)
