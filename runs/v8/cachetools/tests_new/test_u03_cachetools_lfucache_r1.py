"""Pytest tests for LFUCache risk points."""
from cachetools import *
import collections
import copy
import pytest
from hypothesis import given, strategies as st
from cachetools import LFUCache

class ModelCache:
    """Reference model for LFU cache behavior (no bugs)."""

    def __init__(self, maxsize):
        self._data = {}
        self._freq = collections.Counter()
        self._keys = []
        self.maxsize = maxsize

    def __setitem__(self, key, value):
        if key in self._data:
            self._freq[key] += 1
            self._keys.remove(key)
            self._keys.append(key)
        else:
            self._freq[key] = 1
            if len(self._data) >= self.maxsize:
                min_freq = min(self._freq.values())
                candidates = [k for k in self._keys if self._freq[k] == min_freq]
                victim = candidates[0]
                del self._data[victim]
                self._freq.pop(victim)
                self._keys.remove(victim)
            self._data[key] = value
            self._keys.append(key)

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._freq[key] += 1
        self._keys.remove(key)
        self._keys.append(key)
        return self._data[key]

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        self._freq.pop(key)
        self._keys.remove(key)

    def popitem(self):
        if not self._data:
            raise KeyError('LFUCache is empty')
        min_freq = min(self._freq.values())
        candidates = [(k, self._freq[k]) for k in self._keys if self._freq[k] == min_freq]
        victim_key = min(candidates, key=lambda x: (x[1], self._keys.index(x[0])))[0]
        val = self._data.pop(victim_key)
        self._freq.pop(victim_key)
        self._keys.remove(victim_key)
        return (victim_key, val)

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

    @property
    def currsize(self):
        return len(self._data)

def test_popitem_returns_least_frequent():
    """Risk L195: Verify most_common(1) correctly identifies least frequent."""
    c = LFUCache(maxsize=3)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    c['a']
    c['a']
    key, val = c.popitem()
    assert key != 'a'
