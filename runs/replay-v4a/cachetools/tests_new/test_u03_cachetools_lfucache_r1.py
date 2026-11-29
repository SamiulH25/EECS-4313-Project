from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class ReferenceLFU:
    """Reference implementation for LFU cache behavior."""

    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
        self._counter = Counter()
        self.maxsize = maxsize

    def __setitem__(self, key, value):
        if key in self._data:
            old_count = self._counter[key]
            del self._counter[key]
        else:
            old_count = 0
        self._data[key] = value
        self._counter[key] = old_count + 1
        self._evict_if_needed()

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._counter[key] += 1
        return self._data[key]

    def __delitem__(self, key):
        if key in self._data:
            del self._data[key]
            del self._counter[key]

    def pop(self, key, default=None):
        try:
            value = self._data.pop(key)
            del self._counter[key]
            return value
        except KeyError:
            if default is None or default is object():
                raise
            return default

    def _evict_if_needed(self):
        while len(self._data) > self.maxsize:
            min_count = min(self._counter.values())
            candidates = [k for k, v in self._counter.items() if v == min_count]
            oldest = min(candidates, key=lambda k: list(self._data.keys()).index(k))
            del self._data[oldest]
            del self._counter[oldest]

    def popitem(self):
        if not self._data:
            raise KeyError('LFUCache is empty')
        min_count = min(self._counter.values())
        candidates = [k for k, v in self._counter.items() if v == min_count]
        oldest = min(candidates, key=lambda k: list(self._data.keys()).index(k))
        value = self._data.pop(oldest)
        del self._counter[oldest]
        return (oldest, value)

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

def test_popitem_with_different_frequencies():
    """popitem should prefer lower frequency items over higher."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    _ = cache['a']
    result = cache.popitem()
    assert result[0] == 'b'
    assert result[1] == 2

def test_mixed_operations_preserve_lfu_semantics():
    """Complex sequence of set/get/delete should preserve LFU semantics."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']
    _ = cache['a']
    _ = cache['b']
    result = cache.popitem()
    assert result[0] == 'c'
    _ = cache['a']
    result = cache.popitem()
    assert result[0] == 'b'
