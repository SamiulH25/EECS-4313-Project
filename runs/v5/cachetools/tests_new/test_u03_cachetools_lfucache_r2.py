from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from collections import Counter
from cachetools import LFUCache

class RefLFU:

    def __init__(self, maxsize):
        self._data = {}
        self._freq = Counter()
        self._maxsize = maxsize

    def __getitem__(self, key):
        value = self._data[key]
        self._freq[key] += 1
        return value

    def __setitem__(self, key, value):
        if key in self._data:
            self._freq[key] -= 1
        else:
            self._freq[key] = 1
        self._data[key] = value
        while len(self._data) > self._maxsize:
            min_freq = min(self._freq.values())
            candidates = [k for k, v in self._freq.items() if v == min_freq]
            oldest = min(candidates, key=lambda k: next(iter(self._data.keys())))
            del self._data[oldest]
            del self._freq[oldest]

    def __delitem__(self, key):
        del self._data[key]
        del self._freq[key]

    def popitem(self):
        if not self._freq:
            raise KeyError('LFUCache is empty')
        min_freq = min(self._freq.values())
        candidates = [k for k, v in self._freq.items() if v == min_freq]
        oldest = min(candidates, key=lambda k: next(iter(self._data.keys())))
        value = self._data.pop(oldest)
        del self._freq[oldest]
        return (oldest, value)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def keys(self):
        return self._data.keys()

def test_lfu_popitem_returns_least_frequently_used():
    """L195: Verify popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']
    cache['a']
    key, val = cache.popitem()
    assert key in ('b', 'c'), f"Expected 'b' or 'c', got '{key}'"
    assert val in (2, 3), f'Expected 2 or 3, got {val}'

def test_lfu_popitem_with_different_frequencies():
    """L195: Verify popitem correctly identifies least frequent item."""
    cache = LFUCache(maxsize=4)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4
    cache['b']
    cache['c']
    key, val = cache.popitem()
    assert key == 'a', f"Expected 'a' (least freq, oldest), got '{key}'"
    assert val == 1
