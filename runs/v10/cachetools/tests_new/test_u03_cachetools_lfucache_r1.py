from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class ReferenceLFU:
    """Reference implementation of LFU cache for comparison."""

    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = {}
        self._counter = Counter()

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._counter[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            self._counter[key] += 1
        else:
            self._counter[key] = 1
        self._data[key] = value

    def __delitem__(self, key):
        del self._data[key]
        del self._counter[key]

    def pop(self, key, default=None):
        return self._data.pop(key, default)

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def popitem(self):
        if not self._data:
            raise KeyError('LFU is empty')
        min_count = min(self._counter.values())
        candidates = [k for k, v in self._counter.items() if v == min_count]
        candidates.sort(key=lambda k: next(iter((i for i in self._data if i == k))))
        key = candidates[0]
        value = self._data.pop(key)
        del self._counter[key]
        return (key, value)

def test_lfu_popitem_evicts_least_frequent():
    """Test that popitem removes the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']
    _ = cache['a']
    key, value = cache.popitem()
    assert key != 'a'
    assert 'a' in cache
