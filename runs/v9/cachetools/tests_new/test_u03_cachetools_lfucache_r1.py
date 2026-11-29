from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from collections import Counter
from cachetools import LFUCache

class ReferenceLFU:
    """Reference implementation for LFU cache testing."""

    def __init__(self, maxsize):
        self.maxsize = maxsize
        self.data = {}
        self.counter = Counter()
        self._order = []

    def __setitem__(self, key, value):
        if key in self.data:
            self.counter[key] += 1
            self._order.remove(key)
            self._order.append(key)
        else:
            self.data[key] = value
            self.counter[key] = 1
            self._order.append(key)
            while len(self.data) > self.maxsize:
                evict_key = self._order[0]
                del self.data[evict_key]
                del self.counter[evict_key]
                self._order.pop(0)

    def __getitem__(self, key):
        if key not in self.data:
            raise KeyError(key)
        self.counter[key] += 1
        return self.data[key]

    def __delitem__(self, key):
        if key in self.data:
            del self.data[key]
            del self.counter[key]
            self._order.remove(key)

    def popitem(self):
        if not self.data:
            raise KeyError('LFU is empty')
        min_count = min(self.counter.values())
        candidates = [k for k, v in self.counter.items() if v == min_count]
        oldest = min(candidates, key=lambda k: self._order.index(k))
        val = self.data.pop(oldest)
        del self.counter[oldest]
        self._order.remove(oldest)
        return (oldest, val)

    def __contains__(self, key):
        return key in self.data

    def __iter__(self):
        return iter(self.data.keys())

    def __len__(self):
        return len(self.data)

def test_getitem_updates_counter():
    """Test that __getitem__ correctly increments counter."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    assert cache['a'] == 1
    assert getattr(cache, '_LFUCache__counter', {}).get('a', 0) == 1
    cache['a']
    assert getattr(cache, '_LFUCache__counter', {}).get('a', 0) == 2
    cache['a']
    assert getattr(cache, '_LFUCache__counter', {}).get('a', 0) == 3

def test_setitem_decrements_counter_on_new():
    """Test that __setitem__ decrements counter on new keys."""
    cache = LFUCache(maxsize=5)
    assert getattr(cache, '_LFUCache__counter', {}).get('newkey', 0) == 0
    cache['newkey'] = 'value'
    assert getattr(cache, '_LFUCache__counter', {}).get('newkey', 0) == 1

def test_eviction_order_with_equal_counts():
    """Test eviction behavior when multiple items have same frequency."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    cache['c'] = 3
    assert 'b' not in cache
    assert 'c' in cache

def test_multiple_gets_increases_frequency():
    """Test that multiple accesses increase frequency correctly."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']
    cache['a']
    cache['a']
    cache['b']
    cache['d'] = 4
    assert 'a' in cache
    assert 'b' not in cache or 'c' not in cache
