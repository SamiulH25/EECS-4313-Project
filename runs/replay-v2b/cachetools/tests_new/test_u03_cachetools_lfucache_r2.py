from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

def reference_lfu(maxsize, getsizeof=None):
    """Reference implementation of LFU cache for comparison."""

    class RefCache:

        def __init__(self, maxsize, getsizeof=None):
            self._maxsize = maxsize
            self._getsizeof = getsizeof or (lambda x: 1)
            self._data = {}
            self._freq = Counter()
            self._order = []

        def __setitem__(self, key, value):
            if key in self._data:
                old_freq = self._freq[key]
                del self._freq[key]
            else:
                old_freq = 0
            self._data[key] = value
            self._freq[key] = old_freq + 1
            self._order.append(key)
            while len(self._data) > self._maxsize:
                min_freq = min(self._freq.values())
                candidates = [k for k, f in self._freq.items() if f == min_freq]
                candidates.sort(key=self._order.index)
                victim = candidates[0]
                del self._data[victim]
                del self._freq[victim]

        def __getitem__(self, key):
            if key not in self._data:
                raise KeyError(key)
            self._freq[key] += 1
            return self._data[key]

        def __delitem__(self, key):
            if key not in self._data:
                raise KeyError(key)
            del self._data[key]
            del self._freq[key]

        def popitem(self):
            if not self._data:
                raise KeyError('LFUCache is empty')
            min_freq = min(self._freq.values())
            candidates = [k for k, f in self._freq.items() if f == min_freq]
            candidates.sort(key=self._order.index)
            victim = candidates[0]
            value = self._data.pop(victim)
            del self._freq[victim]
            return (victim, value)

        def __contains__(self, key):
            return key in self._data

        def __iter__(self):
            return iter(self._data)

        def __len__(self):
            return len(self._data)

        @property
        def maxsize(self):
            return self._maxsize

        @property
        def currsize(self):
            return len(self._data)

        @property
        def counter(self):
            return self._freq
    return RefCache(maxsize, getsizeof)

class TestLFUCacheEdgeCases:
    """Tests for edge cases and special scenarios."""

    def test_mixed_insert_and_access(self):
        """Mixing insertions and accesses should work correctly."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        _ = cache['a']
        cache['b'] = 2
        _ = cache['b']
        cache['c'] = 3
        cache['d'] = 4
        assert 'c' not in cache
        assert 'd' in cache
