from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from collections import Counter
from cachetools import LFUCache

class SimpleLFU:
    """Reference implementation for LFU cache testing."""

    def __init__(self, maxsize):
        self._data = {}
        self._freq = Counter()
        self._maxsize = maxsize
        self._order = []

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._freq[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            old_freq = self._freq[key]
            self._freq[key] += 1
            if key in self._order and self._order.index(key) < len(self._order) - 1:
                self._order.remove(key)
        elif len(self._data) >= self._maxsize:
            min_freq = min(self._freq.values())
            candidates = [k for k, f in self._freq.items() if f == min_freq]
            if len(candidates) > 1:
                candidates.sort()
                victim = candidates[0]
            else:
                victim = candidates[0]
            del self._data[victim]
            del self._freq[victim]
            if victim in self._order:
                self._order.remove(victim)
        self._data[key] = value
        self._freq[key] = 1
        if key not in self._order:
            self._order.append(key)

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        del self._freq[key]
        if key in self._order:
            self._order.remove(key)

    def pop(self, key, default=None):
        try:
            val = self._data.pop(key)
            del self._freq[key]
            if key in self._order:
                self._order.remove(key)
            return val
        except KeyError:
            if default is not None:
                return default
            raise

    def popitem(self):
        if not self._data:
            raise KeyError('SimpleLFU is empty')
        min_freq = min(self._freq.values())
        candidates = [k for k, f in self._freq.items() if f == min_freq]
        candidates.sort()
        key_to_remove = candidates[0]
        val = self._data.pop(key_to_remove)
        del self._freq[key_to_remove]
        if key_to_remove in self._order:
            self._order.remove(key_to_remove)
        return (key_to_remove, val)

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

def test_lfu_popitem_with_different_frequencies():
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']
    cache['a']
    cache['b']
    result = cache.popitem()
    assert result[0] == 'c'
    assert result[1] == 3
