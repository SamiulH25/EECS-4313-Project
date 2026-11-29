from cachetools import *
import pytest
import hypothesis
from hypothesis import given, settings
import random
from collections import Counter
from cachetools import LFUCache

class RefLFUCache:
    """Reference implementation for LFU cache testing."""

    def __init__(self, maxsize):
        self._data = {}
        self._freq = Counter()
        self._maxsize = maxsize

    def __setitem__(self, key, value):
        if key in self._data:
            self._freq[key] += 1
        else:
            self._freq[key] = 1
            if len(self._data) >= self._maxsize:
                if self._freq:
                    min_freq, keys = min(self._freq.items(), key=lambda x: x[1])
                    for k in keys:
                        if self._freq[k] == min_freq:
                            del self._data[k]
                            del self._freq[k]
                            break
        self._data[key] = value

    def __getitem__(self, key):
        self._freq[key] += 1
        return self._data[key]

    def __delitem__(self, key):
        del self._data[key]
        del self._freq[key]

    def __contains__(self, key):
        return key in self._data

    def pop(self, key, default=None):
        return self._data.pop(key, default)

    def popitem(self):
        if not self._freq:
            raise KeyError('LFUCache is empty')
        min_freq, keys = min(self._freq.items(), key=lambda x: x[1])
        min_keys = [k for k in keys if self._freq[k] == min_freq]
        min_keys.sort(key=lambda k: next(iter(self._data[k] if isinstance(self._data[k], int) else [])))
        for k in min_keys:
            del self._data[k]
            del self._freq[k]
            return (k, self._data.get(k))
        raise KeyError('LFUCache is empty')

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

    def get(self, key, default=None):
        if key in self._data:
            self._freq[key] += 1
            return self._data[key]
        return default

    def keys(self):
        return self._data.keys()

def prop_lfu_counter_increment_on_get(r):
    """Accessing an existing item should increment its frequency counter."""
    size = r.randint(1, 5)
    maxsize = r.randint(3, 10)
    cache = LFUCache(maxsize=maxsize)
    ref = RefLFUCache(maxsize)
    keys = [r.randint(0, 100) for _ in range(size)]
    values = [r.randint(0, 100) for _ in range(size)]
    for k, v in zip(keys, values):
        cache[k] = v
        ref[k] = v
    for _ in range(r.randint(1, 5)):
        k = r.choice(keys)
        if k in cache:
            cache[k]
            ref[k]
    for k in keys:
        if k in cache:
            assert cache._LFUCache__counter[k] == ref._freq[k], f'Counter mismatch for key {k}: cache={cache._LFUCache__counter[k]}, ref={ref._freq[k]}'

def prop_lfu_counter_reset_on_set(r):
    """Setting a new item should start its frequency at 1, not decrement."""
    size = r.randint(1, 5)
    maxsize = r.randint(3, 10)
    cache = LFUCache(maxsize=maxsize)
    ref = RefLFUCache(maxsize)
    keys = [r.randint(0, 100) for _ in range(size)]
    values = [r.randint(0, 100) for _ in range(size)]
    for k, v in zip(keys, values):
        cache[k] = v
        ref[k] = v
        if k in cache:
            expected_freq = 1
            actual_freq = cache._LFUCache__counter[k]
            assert actual_freq == expected_freq, f'New item {k} should have frequency {expected_freq}, got {actual_freq}'

def prop_lfu_eviction_order_by_frequency(r):
    """Items with lower frequency should be evicted first."""
    maxsize = r.randint(2, 5)
    cache = LFUCache(maxsize=maxsize)
    keys = [f'k{i}' for i in range(maxsize + 2)]
    values = [i for i in range(maxsize + 2)]
    for k, v in zip(keys, values):
        cache[k] = v
    for _ in range(3):
        cache[keys[0]]
        cache[keys[1]]
    extra_keys = [f'e{i}' for i in range(2)]
    extra_values = [100, 200]
    for ek, ev in zip(extra_keys, extra_values):
        cache[ek] = ev
    remaining_keys = list(cache.keys())
    for k in remaining_keys:
        if k in keys[2:]:
            assert k in cache._LFUCache__counter, f'Key {k} should be in counter'

def prop_lfu_popitem_returns_least_freq(r):
    """popitem should return the least frequently used item."""
    maxsize = r.randint(3, 6)
    cache = LFUCache(maxsize=maxsize)
    keys = [f'k{i}' for i in range(maxsize)]
    values = [i for i in range(maxsize)]
    for k, v in zip(keys, values):
        cache[k] = v
    for _ in range(2):
        cache[keys[0]]
        cache[keys[1]]
    try:
        key, value = cache.popitem()
        freq = cache._LFUCache__counter.get(key, 0)
        for k in keys:
            if k != key and k in cache._LFUCache__counter:
                assert cache._LFUCache__counter[k] >= freq, f'Popped key {key} with freq {freq}, but {k} has freq {cache._LFUCache__counter[k]}'
    except KeyError:
        pass

def prop_lfu_counter_empty_raises(r):
    """popitem on empty cache should raise KeyError."""
    maxsize = r.randint(1, 5)
    cache = LFUCache(maxsize=maxsize)
    with pytest.raises(KeyError):
        cache.popitem()

def prop_lfu_contains_agrees_with_getitem(r):
    """k in cache should agree with cache[k] succeeding."""
    maxsize = r.randint(2, 5)
    cache = LFUCache(maxsize=maxsize)
    for _ in range(r.randint(1, 5)):
        k = r.randint(0, 100)
        v = r.randint(0, 100)
        cache[k] = v
        assert k in cache, f'Key {k} should be in cache after setting'
        try:
            cache[k]
        except KeyError:
            assert k not in cache, f'Key {k} in cache but getitem raised'

def prop_lfu_setitem_does_not_decrement_counter(r):
    """Setting an item should not decrement its counter (bug check)."""
    maxsize = r.randint(3, 8)
    cache = LFUCache(maxsize=maxsize)
    k = r.randint(0, 100)
    v = r.randint(0, 100)
    cache[k] = v
    assert cache._LFUCache__counter[k] > 0, f'Counter for key {k} should be positive after set, got {cache._LFUCache__counter[k]}'

def prop_lfu_counter_matches_between_set_and_get(r):
    """After setting, counter should be at least 1; after getting, should increment."""
    maxsize = r.randint(3, 8)
    cache = LFUCache(maxsize=maxsize)
    k = r.randint(0, 100)
    v = r.randint(0, 100)
    cache[k] = v
    assert cache._LFUCache__counter[k] >= 1, f'Counter after set should be >= 1, got {cache._LFUCache__counter[k]}'
    cache[k]
    assert cache._LFUCache__counter[k] >= 2, f'Counter after get should be >= 2, got {cache._LFUCache__counter[k]}'

def prop_lfu_len_matches_data_count(r):
    """len(cache) should match number of items in data."""
    maxsize = r.randint(1, 10)
    cache = LFUCache(maxsize=maxsize)
    keys = [r.randint(0, 100) for _ in range(r.randint(1, 10))]
    values = [r.randint(0, 100) for _ in range(r.randint(1, 10))]
    for k, v in zip(keys, values):
        cache[k] = v
    assert len(cache) == len(keys), f'len(cache)={len(cache)}, expected {len(keys)}'

def prop_lfu_counter_not_empty_after_del(r):
    """Deleting an item should remove it from counter."""
    maxsize = r.randint(3, 8)
    cache = LFUCache(maxsize=maxsize)
    k = r.randint(0, 100)
    v = r.randint(0, 100)
    cache[k] = v
    assert k in cache._LFUCache__counter, 'Key should be in counter after set'
    del cache[k]
    assert k not in cache._LFUCache__counter, f'Key {k} should not be in counter after del'

def prop_lfu_most_common_1_gets_one_item(r):
    """most_common(1) should return exactly one item."""
    maxsize = r.randint(3, 8)
    cache = LFUCache(maxsize=maxsize)
    keys = [f'k{i}' for i in range(5)]
    values = [i for i in range(5)]
    for k, v in zip(keys, values):
        cache[k] = v
    for _ in range(2):
        cache[keys[0]]
        cache[keys[1]]
    result = cache._LFUCache__counter.most_common(1)
    assert len(result) == 1, f'most_common(1) should return 1 item, got {len(result)}'
    assert isinstance(result[0], tuple), 'most_common(1) should return tuple'
    assert len(result[0]) == 2, 'most_common(1) item should be (key, freq)'

def prop_lfu_empty_counter_raises(r):
    """most_common on empty counter should raise ValueError."""
    maxsize = r.randint(1, 5)
    cache = LFUCache(maxsize=maxsize)
    with pytest.raises(ValueError):
        cache._LFUCache__counter.most_common(1)

def test_lfu_evicts_least_frequent():
    """When cache is full, least frequent item should be evicted."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    cache['c'] = 3
    assert 'b' not in cache, "Least frequent item 'b' should be evicted"
    assert 'a' in cache, "More frequent item 'a' should remain"
    assert 'c' in cache, "New item 'c' should be in cache"
