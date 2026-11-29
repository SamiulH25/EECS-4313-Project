from cachetools import *
import pytest
from hypothesis import given, strategies as st
import collections
from cachetools import LFUCache

def reference_lfu_cache(maxsize):
    """Reference LFU cache implementation."""

    class RefLFUCache:

        def __init__(self, maxsize):
            self.maxsize = maxsize
            self.data = {}
            self.freq = collections.Counter()
            self.size = 0

        def __setitem__(self, key, value):
            if key in self.data:
                old_freq = self.freq[key]
                del self.freq[key]
                self.freq[key] = 1
            else:
                self.freq[key] = 1
            while len(self.data) >= self.maxsize and len(self.data) > 0:
                min_freq = min(self.freq.values())
                candidates = [k for k, v in self.freq.items() if v == min_freq]
                if not candidates:
                    break
                evict_key = min(candidates)
                del self.freq[evict_key]
                del self.data[evict_key]
                self.size -= 1
            self.data[key] = value
            self.size += 1

        def __getitem__(self, key):
            if key not in self.data:
                raise KeyError(key)
            self.freq[key] += 1
            return self.data[key]

        def __delitem__(self, key):
            if key in self.data:
                del self.data[key]
                del self.freq[key]
                self.size -= 1

        def popitem(self):
            if not self.data:
                raise KeyError('LFUCache is empty')
            min_freq = min(self.freq.values())
            candidates = [k for k, v in self.freq.items() if v == min_freq]
            evict_key = min(candidates)
            val = self.data.pop(evict_key)
            del self.freq[evict_key]
            self.size -= 1
            return (evict_key, val)
    return RefLFUCache

class TestLFUCachePopItem:

    def test_popitem_respects_frequency_after_access(self):
        """Items accessed more often should not be evicted first."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        for _ in range(10):
            cache['a']
        while len(cache) > 1:
            cache.popitem()
        assert 'a' in cache
