import random
'Tests for LFUCache bugs - frequency counter and eviction logic.'
from cachetools import *
import collections
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import LFUCache

class LFURef:
    """Reference implementation of LFU cache for testing."""

    def __init__(self, maxsize):
        self._cache = {}
        self._counter = collections.Counter()
        self.maxsize = maxsize

    def __getitem__(self, key):
        if key in self._cache:
            self._counter[key] += 1
            return self._cache[key]
        raise KeyError(key)

    def __setitem__(self, key, value):
        self._cache[key] = value
        if key not in self._cache:
            self._counter[key] = 0
        else:
            self._counter[key] = 0

    def __delitem__(self, key):
        if key in self._cache:
            del self._cache[key]
            del self._counter[key]

    def popitem(self):
        if not self._counter:
            raise KeyError('LFURef is empty')
        min_key = min(self._counter.keys(), key=lambda k: (self._counter[k], k))
        return (min_key, self._cache.pop(min_key))

    def __contains__(self, key):
        return key in self._cache

    def __iter__(self):
        return iter(self._cache)

    def __len__(self):
        return len(self._cache)

def prop_lfu_new_item_counter_is_zero(r):
    """New items should have counter initialized to 0, not decremented."""
    cache = LFUCache(maxsize=5)
    ref = LFURef(maxsize=5)
    key = r.randint(1, 100)
    value = r.randint(1, 100)
    cache[key] = value
    ref[key] = value
    assert cache._LFUCache__counter[key] == 0, f'New item counter should be 0, got {cache._LFUCache__counter[key]}'
    assert ref._counter[key] == 0, f'Reference new item counter should be 0, got {ref._counter[key]}'

def prop_lfu_counter_resets_on_setitem(r):
    """Setting an existing item should reset its counter to 0."""
    cache = LFUCache(maxsize=5)
    ref = LFURef(maxsize=5)
    k1 = r.randint(1, 100)
    v1 = r.randint(1, 100)
    cache[k1] = v1
    ref[k1] = v1
    _ = cache[k1]
    _ = ref[k1]
    assert cache._LFUCache__counter[k1] == 1, f'Counter should be 1 after get, got {cache._LFUCache__counter[k1]}'
    assert ref._counter[k1] == 1, f'Reference counter should be 1 after get, got {ref._counter[k1]}'
    v2 = r.randint(1, 100)
    cache[k1] = v2
    ref[k1] = v2
    assert cache._LFUCache__counter[k1] == 0, f'Counter should be 0 after set, got {cache._LFUCache__counter[k1]}'
    assert ref._counter[k1] == 0, f'Reference counter should be 0 after set, got {ref._counter[k1]}'

def prop_lfu_getitem_increments_counter(r):
    """Accessing an item should increment its counter."""
    cache = LFUCache(maxsize=5)
    ref = LFURef(maxsize=5)
    k = r.randint(1, 100)
    v = r.randint(1, 100)
    cache[k] = v
    ref[k] = v
    for _ in range(5):
        _ = cache[k]
        _ = ref[k]
    assert cache._LFUCache__counter[k] == 5, f'Counter should be 5 after 5 gets, got {cache._LFUCache__counter[k]}'
    assert ref._counter[k] == 5, f'Reference counter should be 5 after 5 gets, got {ref._counter[k]}'

def prop_lfu_popitem_returns_least_frequent(r):
    """popitem should return the least frequently used item."""
    cache = LFUCache(maxsize=3)
    ref = LFURef(maxsize=3)
    k1 = r.randint(1, 100)
    k2 = r.randint(1, 100)
    k3 = r.randint(1, 100)
    cache[k1] = r.randint(1, 100)
    cache[k2] = r.randint(1, 100)
    cache[k3] = r.randint(1, 100)
    ref[k1] = r.randint(1, 100)
    ref[k2] = r.randint(1, 100)
    ref[k3] = r.randint(1, 100)
    for _ in range(3):
        _ = cache[k1]
        _ = ref[k1]
    returned_key, _ = cache.popitem()
    returned_key_ref, _ = ref.popitem()
    assert returned_key != k1, f'popitem should not return most frequent key {k1}, got {returned_key}'
    assert returned_key_ref != k1, f'Reference popitem should not return most frequent key {k1}, got {returned_key_ref}'

def prop_lfu_popitem_empty_raises_keyerror(r):
    """popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=2)
    ref = LFURef(maxsize=2)
    try:
        cache.popitem()
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass
    try:
        ref.popitem()
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def prop_lfu_popitem_with_tie_breaks_by_key(r):
    """When multiple items have same frequency, popitem should be deterministic."""
    cache = LFUCache(maxsize=3)
    ref = LFURef(maxsize=3)
    k1 = r.randint(1, 100)
    k2 = r.randint(1, 100)
    k3 = r.randint(1, 100)
    cache[k1] = r.randint(1, 100)
    cache[k2] = r.randint(1, 100)
    cache[k3] = r.randint(1, 100)
    ref[k1] = r.randint(1, 100)
    ref[k2] = r.randint(1, 100)
    ref[k3] = r.randint(1, 100)
    returned_key, _ = cache.popitem()
    returned_key_ref, _ = ref.popitem()
    assert returned_key == min(k1, k2, k3), f'Should return smallest key, got {returned_key}'
    assert returned_key_ref == min(k1, k2, k3), f'Reference should return smallest key, got {returned_key_ref}'

def prop_lfu_counter_does_not_exist_for_missing_key(r):
    """Counter should not have entries for keys that don't exist."""
    cache = LFUCache(maxsize=5)
    ref = LFURef(maxsize=5)
    key = r.randint(1, 100)
    assert key not in cache._LFUCache__counter, 'Counter should not have entry for missing key'
    assert key not in ref._counter, 'Reference counter should not have entry for missing key'

def test_lfu_popitem_returns_least_frequent():
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    k1, k2, k3 = (1, 2, 3)
    cache[k1] = 100
    cache[k2] = 200
    cache[k3] = 300
    for _ in range(5):
        _ = cache[k1]
    returned_key, _ = cache.popitem()
    assert returned_key in (k2, k3), f'popitem should return least frequent key, got {returned_key}'

def test_lfu_popitem_with_multiple_items():
    """Test popitem with multiple items having different frequencies."""
    cache = LFUCache(maxsize=4)
    k1, k2, k3, k4 = (1, 2, 3, 4)
    cache[k1] = 1
    cache[k2] = 2
    cache[k3] = 3
    cache[k4] = 4
    for _ in range(3):
        _ = cache[k1]
        _ = cache[k2]
    returned_key, _ = cache.popitem()
    assert returned_key in (k3, k4), f'Should return least frequent key, got {returned_key}'

def test_prop_lfu_popitem_returns_least_frequent_seed0():
    prop_lfu_popitem_returns_least_frequent(random.Random(0))

def test_prop_lfu_popitem_returns_least_frequent_seed1():
    prop_lfu_popitem_returns_least_frequent(random.Random(1))
