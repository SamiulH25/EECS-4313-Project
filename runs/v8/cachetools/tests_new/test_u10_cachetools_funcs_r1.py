"""
Pytest tests for cachetools.cached decorator.

Tests target risk points in the cached() implementation:
- hit/miss counters initialization and updates
- cache_clear() counter resets
- info=False vs info=True paths
- lock=None vs lock provided paths
- cache=None path (no caching)
- boundary values and equivalent call forms
"""
from cachetools import cached
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
from cachetools import LRUCache, cached

class SimpleCache:
    """A simple dict-based cache that tracks hits/misses."""

    def __init__(self):
        self.store = {}
        self.hits = 0
        self.misses = 0

    def get(self, key):
        if key in self.store:
            self.hits += 1
            return self.store[key]
        else:
            self.misses += 1
            raise KeyError(key)

    def set(self, key, value):
        self.store[key] = value

    def clear(self):
        self.store.clear()
        self.hits = 0
        self.misses = 0

    @property
    def size(self):
        return len(self.store)

def test_hit_counter_increments_on_cache_hit():
    """Test that hits counter increments on cache hit (lock=None path)."""

    @cached(cache={}, info=True)
    def f(x):
        return x * 2
    f(1)
    info = f.cache_info()
    assert info.misses == 1
    assert info.hits == 0
    f(1)
    info = f.cache_info()
    assert info.hits == 1
    assert info.misses == 1

def test_mixed_hits_and_misses():
    """Test mixed sequence of hits and misses."""

    @cached(cache={}, info=True)
    def f(x):
        return x * 2
    f(1)
    f(2)
    f(1)
    f(3)
    f(1)
    info = f.cache_info()
    assert info.hits == 2
    assert info.misses == 3
