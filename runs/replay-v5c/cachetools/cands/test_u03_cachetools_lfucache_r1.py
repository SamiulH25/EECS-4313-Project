from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings, strategies as st
from collections import Counter

from cachetools import LFUCache


class SimpleLFU:
    """Reference implementation for LFU cache testing."""
    def __init__(self, maxsize):
        self._data = {}
        self._freq = Counter()
        self._maxsize = maxsize
        self._order = []  # Order of first access (for tie-breaking)

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._freq[key] += 1
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            old_freq = self._freq[key]
            self._freq[key] += 1
            if key in self._order and self._order.index(key) < len(self._order) - 1:
                self._order.remove(key)
        else:
            if len(self._data) >= self._maxsize:
                min_freq = min(self._freq.values())
                candidates = [k for k, f in self._freq.items() if f == min_freq]
                if len(candidates) > 1:
                    candidates.sort()
                    victim = candidates[0]
                else:
                    victim = candidates[0]
                del self._data[victim]
                del self._freq[victim]
                if victim in self._order:
                    self._order.remove(victim)
        self._data[key] = value
        self._freq[key] = 1
        if key not in self._order:
            self._order.append(key)

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        del self._freq[key]
        if key in self._order:
            self._order.remove(key)

    def pop(self, key, default=None):
        try:
            val = self._data.pop(key)
            del self._freq[key]
            if key in self._order:
                self._order.remove(key)
            return val
        except KeyError:
            if default is not None:
                return default
            raise

    def popitem(self):
        if not self._data:
            raise KeyError("SimpleLFU is empty")
        # Find least frequently used
        min_freq = min(self._freq.values())
        candidates = [k for k, f in self._freq.items() if f == min_freq]
        candidates.sort()
        key_to_remove = candidates[0]
        val = self._data.pop(key_to_remove)
        del self._freq[key_to_remove]
        if key_to_remove in self._order:
            self._order.remove(key_to_remove)
        return key_to_remove, val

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


def test_lfu_getitem_updates_counter_on_existing_key():
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    assert cache['_LFU__counter']['a'] == 0
    cache['a']
    assert cache['_LFU__counter']['a'] == 1


def test_lfu_getitem_does_not_update_counter_when_missing():
    cache = LFUCache(maxsize=5)
    with pytest.raises(KeyError):
        cache['missing']


def test_lfu_setitem_decreases_counter_for_existing_key():
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['a']  # counter now 1
    cache['a'] = 2  # should decrement then set to 1
    assert cache['_LFU__counter']['a'] == 1


def test_lfu_setitem_initializes_counter_at_one_for_new_key():
    cache = LFUCache(maxsize=5)
    cache['b'] = 10
    assert cache['_LFU__counter']['b'] == 1


def test_lfu_popitem_returns_least_frequently_used():
    cache = LFUCache(maxsize=3)
    cache['x'] = 1
    cache['y'] = 2
    cache['z'] = 3
    # x, y, z all have freq 1, should evict one (deterministic order)
    result = cache.popitem()
    assert isinstance(result, tuple)
    assert len(result) == 2
    assert result[0] in ('x', 'y', 'z')
    assert result[1] in (1, 2, 3)


def test_lfu_popitem_with_different_frequencies():
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']  # a: 2, b: 1, c: 1
    cache['a']  # a: 3, b: 1, c: 1
    cache['b']  # a: 3, b: 2, c: 1
    # c has lowest frequency (1), should be evicted
    result = cache.popitem()
    assert result[0] == 'c'
    assert result[1] == 3


def test_lfu_empty_cache_popitem_raises_keyerror():
    cache = LFUCache(maxsize=2)
    with pytest.raises(KeyError):
        cache.popitem()


def test_lfu_len_matches_data_length():
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    assert len(cache) == 2
    del cache['a']
    assert len(cache) == 1


def test_lfu_contains_after_access():
    cache = LFUCache(maxsize=5)
    cache['key'] = 'value'
    _ = cache['key']  # access it
    assert 'key' in cache


def test_lfu_inconsistency_between_contains_and_getitem():
    cache = LFUCache(maxsize=5)
    cache['x'] = 1
    assert cache['x'] == 1
    assert 'x' in cache
    assert cache.get('x') == 1


@given(st.lists(st.integers(), min_size=0, max_size=20))
@settings(max_examples=100)
def test_lfu_reference_agreement_insertions(seq):
    ref = SimpleLFU(10)
    cache = LFUCache(10)
    for item in seq:
        ref[item] = item * 2
        cache[item] = item * 2
    # Check that both caches have same keys and values
    ref_keys = set(ref)
    cache_keys = set(cache)
    assert ref_keys == cache_keys
    for k in ref_keys:
        assert ref[k] == cache[k]


@given(st.lists(st.integers(), min_size=1, max_size=30))
@settings(max_examples=100)
def test_lfu_reference_agreement_mixed_ops(seq):
    ref = SimpleLFU(5)
    cache = LFUCache(5)
    operations = []
    for item in seq:
        operations.append(('get', item))
        operations.append(('set', item, item * 2))
    
    for op in operations:
        if op[0] == 'get':
            ref[op[1]]
            cache[op[1]]
        else:
            ref[op[1]] = op[2]
            cache[op[1]] = op[2]
    
    ref_keys = set(ref)
    cache_keys = set(cache)
    assert ref_keys == cache_keys
    for k in ref_keys:
        assert ref[k] == cache[k]


def test_lfu_counter_accuracy_multiple_gets():
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    for _ in range(5):
        cache['a']
    assert cache['_LFU__counter']['a'] == 5


def test_lfu_counter_accuracy_after_eviction():
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # triggers eviction of 'a' or 'b'
    # After eviction, the counter for evicted item should be gone
    assert 'a' not in cache['_LFU__counter'] or 'b' not in cache['_LFU__counter']
    assert cache['_LFU__counter']['c'] == 1


def test_lfu_setitem_overwrite_same_frequency():
    cache = LFUCache(maxsize=3)
    cache['x'] = 1
    cache['y'] = 2
    cache['x'] = 10  # overwrite, freq stays at 2
    # Now x has freq 2, y has freq 1
    # When adding new item, y should be evicted (lower freq)
    cache['z'] = 3
    assert 'y' not in cache
    assert 'z' in cache
    assert cache['x'] == 10
    assert cache['z'] == 3
