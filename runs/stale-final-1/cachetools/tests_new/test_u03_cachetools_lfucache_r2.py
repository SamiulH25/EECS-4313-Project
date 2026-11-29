"""Tests for LFUCache - exposing bugs at risk points."""
from cachetools import *
import collections
import random
from cachetools import LFUCache
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st

def prop_lfu_new_key_counter_starts_at_one(r):
    """New keys should have counter starting at 1, not -1."""
    cache = LFUCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert cache._LFUCache__counter[key] == 1, f'New key counter should be 1, got {cache._LFUCache__counter[key]}'

def prop_lfu_getitem_counter_increments_correctly(r):
    """Getting an existing item should increment its counter."""
    cache = LFUCache(maxsize=10)
    key = str(r.random())
    value = r.randint(0, 100)
    cache[key] = value
    assert cache._LFUCache__counter[key] == 1, 'Initial set should give counter 1'
    cache[key]
    assert cache._LFUCache__counter[key] == 2, f'After get, counter should be 2, got {cache._LFUCache__counter[key]}'
    cache[key]
    assert cache._LFUCache__counter[key] == 3, f'After 2 gets, counter should be 3, got {cache._LFUCache__counter[key]}'

def prop_lfu_setitem_overwrite_resets_counter(r):
    """Overwriting an existing key should reset its counter to 1."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert cache._LFUCache__counter[key] == 1
    cache[key] = 200
    assert cache._LFUCache__counter[key] == 1, f'After overwrite, counter should reset to 1, got {cache._LFUCache__counter[key]}'

def prop_lfu_popitem_returns_least_frequently_used(r):
    """popitem should return the item with the lowest counter value."""
    cache = LFUCache(maxsize=5)
    for i in range(5):
        key = f'k{i}'
        cache[key] = i
    for _ in range(3):
        cache['k0']
    for _ in range(1):
        cache['k1']
    key, value = cache.popitem()
    assert key != 'k0', f'k0 should not be least frequently used, got {key}'

def prop_lfu_counter_does_not_count_misses(r):
    """Accessing a non-existent key should not affect counters."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    try:
        cache[key]
    except KeyError:
        pass
    assert key not in cache._LFUCache__counter, 'Counter should not contain missing key'

def prop_lfu_cache_evicts_least_frequent_first(r):
    """When cache is full, should evict the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        cache['a']
    cache['d'] = 4
    assert 'a' in cache, 'Most frequently used item should not be evicted'
    assert 'd' in cache, 'New item should be in cache'

def prop_lfu_empty_cache_popitem_raises(r):
    """popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=3)
    with pytest.raises(KeyError):
        cache.popitem()

def prop_lfu_counter_resets_on_delitem(r):
    """Deleting an item should remove it from counter."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert key in cache._LFUCache__counter
    del cache[key]
    assert key not in cache._LFUCache__counter, 'Counter should not contain deleted key'

def prop_lfu_maxsize_one_cache(r):
    """Cache with maxsize=1 should work correctly."""
    cache = LFUCache(maxsize=1)
    cache['a'] = 1
    assert 'a' in cache
    cache['b'] = 2
    assert 'b' in cache
    assert 'a' not in cache, 'First item should be evicted when maxsize=1'

def prop_lfu_many_operations_consistency(r):
    """After many operations, cache state should be consistent."""
    cache = LFUCache(maxsize=10)
    keys = [f'k{i}' for i in range(20)]
    values = [r.randint(0, 1000) for _ in range(20)]
    for _ in range(50):
        op = r.choice(['set', 'get', 'delete'])
        idx = r.randint(0, len(keys) - 1)
        key = keys[idx]
        if op == 'set':
            cache[key] = values[idx]
        elif op == 'get':
            try:
                cache[key]
            except KeyError:
                pass
        elif op == 'delete':
            try:
                del cache[key]
            except KeyError:
                pass
    for key in keys:
        if key in cache:
            assert cache[key] == values[keys.index(key)]

def prop_lfu_counter_matches_access_pattern(r):
    """Counter should accurately reflect access frequency."""
    cache = LFUCache(maxsize=20)
    for i in range(5):
        cache[f'k{i}'] = i
    access_counts = [0, 3, 1, 2, 0]
    for i, count in enumerate(access_counts):
        for _ in range(count):
            cache[f'k{i}']
    for i in range(5):
        expected = 1 + access_counts[i]
        actual = cache._LFUCache__counter[f'k{i}']
        assert actual == expected, f'k{i}: expected {expected}, got {actual}'

def prop_lfu_mixed_set_and_get(r):
    """Mixing set and get operations should work correctly."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(4):
        cache['b']
    cache['d'] = 4
    cache['e'] = 5
    assert 'e' in cache
    assert 'a' not in cache or 'c' not in cache

def prop_lfu_counter_increments_on_get_not_set(r):
    """Getting an item increments counter, setting does not (for new items)."""
    cache = LFUCCache(maxsize=10)
    cache['x'] = 100
    assert cache._LFUCache__counter['x'] == 1
    cache['x']
    assert cache._LFUCache__counter['x'] == 2
    cache['x'] = 200
    assert cache._LFUCache__counter['x'] == 1, 'Overwrite should reset counter'

def prop_lfu_getitem_nonexistent_does_not_crash(r):
    """Getting a non-existent key should raise KeyError without affecting state."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    with pytest.raises(KeyError):
        cache[key]
    assert len(cache) == 0

def prop_lfu_setitem_nonexistent_creates_entry(r):
    """Setting a non-existent key should create it with counter 1."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert key in cache
    assert cache._LFUCache__counter[key] == 1

def prop_lfu_multiple_keys_same_frequency(r):
    """When multiple keys have same frequency, behavior should be deterministic."""
    cache = LFUCCache(maxsize=4)
    for i in range(4):
        cache[f'k{i}'] = i
    for i in range(4):
        assert cache._LFUCache__counter[f'k{i}'] == 1
    cache['extra'] = 100
    assert 'extra' in cache
    assert sum((1 for i in range(4) if f'k{i}' in cache)) == 3

def prop_lfu_large_cache_stress(r):
    """Stress test with many items."""
    cache = LFUCache(maxsize=100)
    for i in range(150):
        cache[f'item{i}'] = i
    assert cache.currsize == 100
    for i in range(100):
        cache[f'item{i}']
    for i in range(50):
        cache[f'new{i}'] = i
    assert cache.currsize == 100

def prop_lfu_counter_zero_after_del(r):
    """After deleting, counter should not have the key."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert key in cache._LFUCache__counter
    del cache[key]
    assert key not in cache._LFUCache__counter
    assert cache._LFUCache__counter[key] == 0, 'Counter should not have deleted key'

def prop_lfu_getitem_on_new_item(r):
    """Getting a newly set item should increment counter from 1 to 2."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert cache._LFUCache__counter[key] == 1
    cache[key]
    assert cache._LFUCache__counter[key] == 2

def prop_lfu_setitem_on_existing_item(r):
    """Setting an existing item should reset counter to 1."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    cache[key] = 100
    assert cache._LFUCache__counter[key] == 1
    cache[key] = 200
    assert cache._LFUCache__counter[key] == 1, 'Counter should reset on set'

def prop_lfu_popitem_with_one_item(r):
    """popitem with one item should return that item."""
    cache = LFUCCache(maxsize=10)
    key = str(r.random())
    value = r.randint(0, 100)
    cache[key] = value
    returned_key, returned_value = cache.popitem()
    assert returned_key == key
    assert returned_value == value
    assert len(cache) == 0

def prop_lfu_popitem_with_multiple_items(r):
    """popitem with multiple items should return the least frequent."""
    cache = LFUCCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        cache['a']
    key, value = cache.popitem()
    assert key != 'a', 'Most frequent item should not be evicted'
    assert key in ['b', 'c'], f'Should evict b or c, got {key}'

def prop_lfu_counter_after_many_gets(r):
    """Counter should accumulate correctly after many gets."""
    cache = LFUCCache(maxsize=10)
    cache['x'] = 100
    for i in range(100):
        cache['x']
    assert cache._LFUCache__counter['x'] == 101, f'Expected 101 (1 set + 100 gets), got {cache._LFUCache__counter['x']}'

def prop_lfu_counter_after_many_sets(r):
    """Counter should reset on each set."""
    cache = LFUCCache(maxsize=10)
    cache['x'] = 100
    assert cache._LFUCache__counter['x'] == 1
    cache['x'] = 200
    assert cache._LFUCache__counter['x'] == 1, 'Should reset on set'
    cache['x'] = 300
    assert cache._LFUCache__counter['x'] == 1, 'Should reset on set'

def prop_lfu_mixed_operations_sequence(r):
    """Complex sequence of operations should maintain invariants."""
    cache = LFUCCache(maxsize=5)
    for i in range(3):
        cache[f'a{i}'] = i
    for _ in range(3):
        cache['a0']
    for i in range(3, 5):
        cache[f'a{i}'] = i
    for _ in range(2):
        cache['a1']
    assert 'a0' in cache
    assert 'a1' in cache
    assert 'a2' in cache
    assert 'a3' in cache
    assert 'a4' in cache

def prop_lfu_counter_does_not_count_duplicate_keys(r):
    """Setting the same key multiple times should reset counter each time."""
    cache = LFUCCache(maxsize=10)
    cache['x'] = 1
    assert cache._LFUCache__counter['x'] == 1
    cache['x'] = 2
    assert cache._LFUCache__counter['x'] == 1, 'Should reset on set'
    cache['x'] = 3
    assert cache._LFUCache__counter['x'] == 1, 'Should reset on set'
    cache['x']
    assert cache._LFUCache__counter['x'] == 2

def prop_lfu_empty_cache_len(r):
    """Empty cache should have len 0."""
    cache = LFUCCache(maxsize=10)
    assert len(cache) == 0

def prop_lfu_single_item_cache(r):
    """Cache with one item should work."""
    cache = LFUCCache(maxsize=1)
    cache['x'] = 1
    assert len(cache) == 1
    assert cache['x'] == 1
    cache['y'] = 2
    assert len(cache) == 1
    assert 'y' in cache
    assert 'x' not in cache

def prop_lfu_counter_initialization(r):
    """Counter should be empty initially."""
    cache = LFUCCache(maxsize=10)
    assert len(cache._LFUCache__counter) == 0

def prop_lfu_counter_after_set(r):
    """Counter should have one entry after one set."""
    cache = LFUCCache(maxsize=10)
    cache['x'] = 1
    assert len(cache._LFUCache__counter) == 1
    assert cache._LFUCache__counter['x'] == 1

def test_prop_lfu_popitem_returns_least_frequently_used_seed0():
    prop_lfu_popitem_returns_least_frequently_used(random.Random(0))

def test_prop_lfu_popitem_returns_least_frequently_used_seed1():
    prop_lfu_popitem_returns_least_frequently_used(random.Random(1))

def test_prop_lfu_cache_evicts_least_frequent_first_seed0():
    prop_lfu_cache_evicts_least_frequent_first(random.Random(0))

def test_prop_lfu_cache_evicts_least_frequent_first_seed1():
    prop_lfu_cache_evicts_least_frequent_first(random.Random(1))
