from cachetools import *
import pytest
from hypothesis import given, strategies as st
import collections
from cachetools import LFUCache
_marker = object()

class ReferenceLFU:

    def __init__(self, maxsize):
        self._maxsize = maxsize
        self._data = {}
        self._freq = collections.Counter()

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._freq[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            old_freq = self._freq[key]
            self._freq[key] -= 1
        else:
            pass
        self._data[key] = value
        self._freq[key] += 1
        while len(self._data) > self._maxsize:
            lfu_key = min(self._freq.keys(), key=lambda k: self._freq[k])
            del self._data[lfu_key]
            del self._freq[lfu_key]

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        del self._freq[key]

    def popitem(self):
        if not self._data:
            raise KeyError('LFU is empty')
        min_freq = min(self._freq.values())
        candidates = [k for k, v in self._freq.items() if v == min_freq]
        key_to_remove = min(candidates)
        val = self._data.pop(key_to_remove)
        del self._freq[key_to_remove]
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

    def pop(self, key, default=_marker):
        try:
            return self.__delitem__(key)
        except KeyError:
            if default is not None:
                return default
            raise

    @property
    def maxsize(self):
        return self._maxsize

    @property
    def currsize(self):
        return len(self._data)

def test_lfu_multiple_accesses_increase_priority():
    """Test that multiple accesses increase an item's priority (frequency)."""
    cache = LFUCache(maxsize=3)
    cache['hot'] = 1
    cache['hot']
    cache['hot']
    cache['cold1'] = 2
    cache['cold2'] = 3
    cache['evict_me'] = 4
    assert 'hot' in cache
    assert 'cold2' in cache
