from cachetools import *
import pytest
from cachetools import LFUCache
from hypothesis import given, strategies as st

class ReferenceLFU:
    """Reference implementation of LFU cache for comparison."""

    def __init__(self, maxsize):
        self._data = {}
        self._counter = {}
        self._min_freq = 0
        self.maxsize = maxsize

    def __setitem__(self, key, value):
        if key in self._data:
            freq = self._counter[key]
            del self._data[key]
        else:
            if len(self._data) >= self.maxsize and self._min_freq < self._counter.get(key, 0):
                min_key = next((k for k, v in self._counter.items() if v == self._min_freq))
                del self._counter[min_key]
                del self._data[min_key]
                if not self._counter or self._counter[min_key] != self._min_freq:
                    self._min_freq += 1
            elif len(self._data) >= self.maxsize:
                min_key = next((k for k, v in self._counter.items() if v == self._min_freq))
                del self._counter[min_key]
                del self._data[min_key]
            if len(self._data) >= self.maxsize:
                min_key = next((k for k, v in self._counter.items() if v == self._min_freq))
                del self._counter[min_key]
                del self._data[min_key]
        self._data[key] = value
        self._counter[key] = 1
        self._min_freq = 1

    def __getitem__(self, key):
        value = self._data[key]
        self._counter[key] += 1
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

    def pop(self, key, default=None):
        if key not in self._data:
            raise KeyError(key)
        value = self._data.pop(key)
        del self._counter[key]
        return value

    def popitem(self):
        if not self._data:
            raise KeyError('LFU is empty')
        min_keys = [k for k, v in self._counter.items() if v == min(self._counter.values())]
        min_key = sorted(min_keys)[0]
        value = self._data.pop(min_key)
        del self._counter[min_key]
        return (min_key, value)

@given(st.lists(st.integers(1, 10), min_size=1, max_size=10))
def test_lfu_popitem_returns_least_frequent(data):
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=5)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    cache[4] = 40
    cache[5] = 50
    cache[1]
    cache[1]
    cache[2]
    cache[4]
    result = cache.popitem()
    assert result[1] in [30, 50], f'Expected 30 or 50 (freq 1), got {result[1]}'

def test_lfu_multiple_accesses_same_item():
    """Test that multiple accesses to same item increment counter correctly."""
    cache = LFUCache(maxsize=3)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    cache[1]
    cache[1]
    cache[1]
    cache[2]
    cache[3]
    result = cache.popitem()
    assert result[1] in [20, 30], f'Expected 20 or 30, got {result[1]}'
