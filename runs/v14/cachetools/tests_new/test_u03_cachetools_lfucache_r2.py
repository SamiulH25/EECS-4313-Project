"""Tests for LFUCache focusing on counter manipulation and eviction order."""
from cachetools import *
import pytest
import hypothesis
from hypothesis import given, settings, strategies as st
from collections import Counter
from cachetools import LFUCache

class LFURef:
    """Reference LFU cache for testing against."""

    def __init__(self, maxsize):
        self._cache = {}
        self._counter = Counter()
        self._maxsize = maxsize

    def __getitem__(self, key):
        if key in self._cache:
            self._counter[key] += 1
            return self._cache[key]
        raise KeyError(key)

    def __setitem__(self, key, value):
        if key in self._cache:
            self._cache[key] = value
        else:
            self._cache[key] = value
            self._counter[key] = 1

    def __delitem__(self, key):
        del self._cache[key]
        del self._counter[key]

    def __contains__(self, key):
        return key in self._cache

    def __iter__(self):
        return iter(self._cache)

    def __len__(self):
        return len(self._cache)

    def popitem(self):
        if not self._cache:
            raise KeyError('LFURef is empty')
        if not self._counter:
            key = next(iter(self._cache))
        else:
            min_freq = min(self._counter.values())
            min_keys = [k for k, v in self._counter.items() if v == min_freq]
            min_keys.sort(key=lambda k: next((i for i, (k2, _) in enumerate(self._cache.items()) if k2 == k)))
            key = min_keys[0]
        value = self._cache.pop(key)
        del self._counter[key]
        return (key, value)

@hypothesis.settings(max_examples=50)
@given(st.integers(min_value=1, max_value=10), st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=5))
def prop_lfu_counter_increment_on_setitem(r):
    """
    Property: When __setitem__ is called, the counter should be initialized or updated.
    For new keys, counter should be at least 1. For existing keys, counter should not decrease.
    """
    maxsize = r
    ref = LFURef(maxsize)
    lfu = LFUCache(maxsize)
    for key, value in r:
        ref[key] = value
        lfu[key] = value
        for k in ref:
            ref_count = ref._counter[k]
            lfu_count = lfu._LFUCache__counter[k]
            assert lfu_count == ref_count, f'Counter mismatch for key {k}: ref={ref_count}, lfu={lfu_count}'

@hypothesis.settings(max_examples=50)
@given(st.integers(min_value=1, max_value=5), st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=3))
def prop_lfu_counter_decrements_on_getitem(r):
    """
    Property: When __getitem__ is called on an existing key, counter should increment.
    """
    maxsize = r
    ref = LFURef(maxsize)
    lfu = LFUCache(maxsize)
    for key, value in r:
        ref[key] = value
        lfu[key] = value
        for _ in range(3):
            ref[key]
            lfu[key]
        for k in ref:
            ref_count = ref._counter[k]
            lfu_count = lfu._LFUCache__counter[k]
            assert lfu_count == ref_count, f'Counter mismatch for key {k}: ref={ref_count}, lfu={lfu_count}'

@hypothesis.settings(max_examples=50)
@given(st.integers(min_value=2, max_value=5), st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=2))
def prop_lfu_popitem_returns_least_frequent(r):
    """
    Property: popitem should return the least frequently used item.
    """
    maxsize = r
    ref = LFURef(maxsize)
    lfu = LFUCache(maxsize)
    keys = list(range(len(r)))
    for i, k in enumerate(keys):
        ref[k] = i
        lfu[k] = i
    for _ in range(5):
        ref[keys[0]]
        lfu[keys[0]]
    for _ in range(3):
        ref[keys[1]]
        lfu[keys[1]]
    ref_copy = LFURef(maxsize)
    lfu_copy = LFUCache(maxsize)
    for i, k in enumerate(keys):
        ref_copy[k] = i
        lfu_copy[k] = i
    for _ in range(10):
        ref_copy[keys[0]]
        lfu_copy[keys[0]]
    ref_popped = []
    lfu_popped = []
    while ref_copy._cache:
        ref_key, ref_val = ref_copy.popitem()
        lfu_key, lfu_val = lfu_copy.popitem()
        ref_popped.append(ref_key)
        lfu_popped.append(lfu_key)
    assert ref_popped == lfu_popped, f'Eviction order mismatch: ref={ref_popped}, lfu={lfu_popped}'

@hypothesis.settings(max_examples=50)
@given(st.integers(min_value=1, max_value=3), st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=2))
def prop_lfu_eviction_order_with_ties(r):
    """
    Property: When items have equal frequency, eviction order should be deterministic.
    """
    maxsize = r
    ref = LFURef(maxsize)
    lfu = LFUCache(maxsize)
    keys = list(range(len(r)))
    for k in keys:
        ref[k] = k
        lfu[k] = k
    ref_popped = []
    lfu_popped = []
    while ref._cache:
        ref_key, _ = ref.popitem()
        lfu_key, _ = lfu.popitem()
        ref_popped.append(ref_key)
        lfu_popped.append(lfu_key)
    assert ref_popped == lfu_popped, f'Eviction order mismatch: ref={ref_popped}, lfu={lfu_popped}'

@hypothesis.settings(max_examples=50)
@given(st.integers(min_value=1, max_value=5), st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=3))
def prop_lfu_counter_after_eviction(r):
    """
    Property: After popitem, the counter for the popped key should be removed.
    """
    maxsize = r
    ref = LFURef(maxsize)
    lfu = LFUCache(maxsize)
    keys = list(range(len(r)))
    for k in keys:
        ref[k] = k
        lfu[k] = k
    ref_key, _ = ref.popitem()
    lfu_key, _ = lfu.popitem()
    assert ref_key == lfu_key, f'Popped key mismatch: ref={ref_key}, lfu={lfu_key}'
    assert ref_key not in ref._counter, f'Popped key {ref_key} still in ref counter'
    assert lfu_key not in lfu._LFUCache__counter, f'Popped key {lfu_key} still in lfu counter'

def test_lfu_popitem_returns_least_frequent():
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        cache['a']
    cache['b']
    cache['c']
    key, _ = cache.popitem()
    assert key in ('b', 'c'), f"Expected 'b' or 'c' (least frequent), got '{key}'"
    assert 'a' in cache
