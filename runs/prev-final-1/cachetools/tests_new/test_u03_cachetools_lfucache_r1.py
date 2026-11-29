"""Tests for LFUCache to expose bugs in __init__, __getitem__, __setitem__, __delitem__, popitem."""
from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from collections import Counter
from cachetools import LFUCache

class LFUReference:
    """Reference implementation of LFU cache for comparison."""

    def __init__(self, maxsize, getsizeof=None):
        self._maxsize = maxsize
        self._data = {}
        self._freq = Counter()
        self._getsizeof = getsizeof

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._freq[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value
        if key in self._freq:
            pass
        else:
            self._freq[key] = 0

    def __delitem__(self, key):
        del self._data[key]
        del self._freq[key]

    def popitem(self):
        if not self._data:
            raise KeyError('LFUReference is empty')
        min_freq = min(self._freq.values())
        candidates = [k for k, v in self._freq.items() if v == min_freq]
        key = min(candidates)
        value = self._data.pop(key)
        del self._freq[key]
        return (key, value)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

def test_lfu_popitem_evicts_least_frequent():
    """Test that popitem removes the least frequently used item."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    key, value = cache.popitem()
    assert key == 'b'
    assert value == 2

def test_lfu_differential_random_operations():
    """Differential test with random operations against reference."""

    @given(maxsize=st.integers(min_value=1, max_value=10), ops=st.lists(st.sampled_from(['get', 'set', 'del', 'popitem']), min_size=1, max_size=50))
    @settings(max_examples=50)
    def test_ops(maxsize, ops):
        ref = LFUReference(maxsize=maxsize)
        cache = LFUCache(maxsize=maxsize)
        for op in ops:
            if op == 'get':
                key = str(len(cache))
                try:
                    cache[key]
                except KeyError:
                    pass
                try:
                    ref[key]
                except KeyError:
                    pass
            elif op == 'set':
                key = str(len(cache))
                value = len(cache)
                cache[key] = value
                ref[key] = value
            elif op == 'del':
                key = str(len(cache))
                try:
                    del cache[key]
                    del ref[key]
                except KeyError:
                    pass
            elif op == 'popitem':
                try:
                    c_key, c_val = cache.popitem()
                    r_key, r_val = ref.popitem()
                    assert c_key == r_key, f'popitem mismatch: cache={c_key}, ref={r_key}'
                    assert c_val == r_val, f'popitem value mismatch: cache={c_val}, ref={r_val}'
                except KeyError:
                    pass
                try:
                    ref.popitem()
                except KeyError:
                    pass
    test_ops()
