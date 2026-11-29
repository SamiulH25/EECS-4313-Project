from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import LFUCache

class RefLFUCache:

    def __init__(self, maxsize):
        self.maxsize = maxsize
        self.store = {}
        self.freq = {}

    def _evict(self):
        if not self.freq:
            return None
        min_freq = min(self.freq.values())
        candidates = [k for k, v in self.freq.items() if v == min_freq]
        oldest = min(candidates, key=lambda k: next((i for i, item in enumerate(self.store.items()) if item[0] == k)))
        del self.store[oldest]
        del self.freq[oldest]
        return oldest

    def __getitem__(self, key):
        value = self.store[key]
        self.freq[key] = self.freq.get(key, 0) + 1
        return value

    def __setitem__(self, key, value):
        if key in self.store:
            del self.freq[key]
        elif len(self.store) >= self.maxsize and self._evict():
            pass
        self.store[key] = value
        self.freq[key] = 1

    def __delitem__(self, key):
        del self.store[key]
        del self.freq[key]

    def popitem(self):
        if not self.store:
            raise KeyError('LFUCache is empty')
        min_freq = min(self.freq.values())
        candidates = [k for k, v in self.freq.items() if v == min_freq]
        oldest = min(candidates, key=lambda k: next((i for i, item in enumerate(self.store.items()) if item[0] == k)))
        value = self.store.pop(oldest)
        del self.freq[oldest]
        return (oldest, value)

    def __contains__(self, key):
        return key in self.store

    def __len__(self):
        return len(self.store)

    def __iter__(self):
        return iter(self.store)

def test_popitem_evicts_item_with_lowest_frequency():
    """Items with lower frequency should be evicted before those with higher frequency."""
    c = LFUCache(maxsize=3)
    c['a'] = 1
    c['b'] = 2
    c['a']
    c['c'] = 3
    key, value = c.popitem()
    assert key == 'b', f"Expected 'b' (lowest freq), got {key}"
    assert value == 2
