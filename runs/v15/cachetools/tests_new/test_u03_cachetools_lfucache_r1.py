"""Tests for LFUCache frequency tracking and eviction."""
from cachetools import *
import random
import collections
from hypothesis import given, strategies as st
from cachetools import LFUCache

def prop_lfu_counter_increases_on_get(r):
    """Each getitem access should increment the frequency counter."""
    cache = LFUCache(maxsize=5)
    cache[1] = 100
    for _ in range(10):
        cache[1]
        assert cache._LFUCache__counter[1] == 10, 'Counter should be 10 after 10 gets'
    cache[2] = 200
    cache[2]
    assert cache._LFUCache__counter[2] == 1, 'New item counter should be 1'

def prop_lfu_evicts_least_frequent(r):
    """When cache is full, least frequently used item should be evicted."""
    cache = LFUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    for _ in range(10):
        cache[1]
    cache[3] = 3
    assert 1 in cache, 'Key 1 (most frequent) should stay'
    assert 2 not in cache, 'Key 2 (least frequent) should be evicted'
    assert 3 in cache, 'Key 3 should be added'

def prop_lfu_setitem_resets_counter(r):
    """Setting an existing item should reset its counter to 0."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    cache[1]
    cache[1] = 2
    assert cache._LFUCache__counter[1] == 0, 'Counter should be 0 after re-set'

def prop_lfu_empty_popitem_raises_keyerror(r):
    """popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=3)
    try:
        cache.popitem()
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def prop_lfu_same_frequency_eviction_order(r):
    """When items have same frequency, eviction order is deterministic."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[4] = 4
    assert 1 not in cache, 'Key 1 should be evicted first'
    assert 2 in cache, 'Key 2 should remain'
    assert 3 in cache, 'Key 3 should remain'
    assert 4 in cache, 'Key 4 should be added'

def prop_lfu_counter_not_increased_for_missing_key(r):
    """Getting a missing key should not increment counter."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    try:
        cache[2]
    except KeyError:
        pass
    assert 2 not in cache, 'Missing key should not be in cache'
    assert 1 in cache, 'Existing key should remain'

def prop_lfu_counter_tracks_frequency_across_operations(r):
    """Counter should accurately track access frequency."""
    cache = LFUCache(maxsize=10)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[1]
    cache[1]
    cache[2]
    expected_counters = {1: 2, 2: 1, 3: 0}
    for k, expected in expected_counters.items():
        assert cache._LFUCache__counter[k] == expected, f'Counter for key {k} should be {expected}'

def prop_lfu_setitem_on_empty_cache(r):
    """Setting on empty cache should work correctly."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    assert len(cache) == 1
    assert 1 in cache
    assert cache[1] == 1

def prop_lfu_setitem_overwrites_existing(r):
    """Setting existing key should overwrite value and reset counter."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[1]
    assert cache._LFUCache__counter[1] == 1
    cache[1] = 2
    assert cache[1] == 2
    assert cache._LFUCache__counter[1] == 0

def prop_lfu_getitem_does_not_evict(r):
    """Getting an item should not cause it to be evicted."""
    cache = LFUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    for _ in range(5):
        cache[1]
    assert 1 in cache, 'Key 1 should not be evicted'
    assert cache[1] == 1

def prop_lfu_counter_initialization_on_new_item(r):
    """New items should have counter initialized correctly."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    assert cache._LFUCache__counter[1] == 0, 'New item should have counter 0'
    cache[2] = 2
    assert cache._LFUCache__counter[2] == 0, 'New item should have counter 0'

def prop_lfu_multiple_evictions(r):
    """Multiple evictions should work correctly."""
    cache = LFUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[4] = 4
    assert 3 in cache
    assert 4 in cache
    assert 1 not in cache
    assert 2 not in cache

def prop_lfu_counter_does_not_exist_for_missing_key(r):
    """Counter should not have entries for missing keys."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    try:
        cache[2]
    except KeyError:
        pass
    assert 2 not in cache._LFUCache__counter
    assert 1 in cache._LFUCache__counter

def prop_lfu_getitem_after_setitem(r):
    """Getting after setting should work correctly."""
    cache = LFUCache(maxsize=3)
    cache[1] = 100
    assert cache[1] == 100
    assert cache._LFUCache__counter[1] == 0
    cache[1]
    assert cache._LFUCache__counter[1] == 1

def prop_lfu_counter_with_large_frequency_gap(r):
    """Eviction should work with large frequency differences."""
    cache = LFUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    for _ in range(100):
        cache[1]
    cache[3] = 3
    assert 1 in cache
    assert 2 not in cache
    assert 3 in cache

def prop_lfu_setitem_does_not_increment_counter(r):
    """Setting an item should not increment its counter."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    assert cache._LFUCache__counter[1] == 0
    cache[1] = 2
    assert cache._LFUCache__counter[1] == 0, 'Re-set should not increment counter'

def prop_lfu_getitem_resets_counter_on_set(r):
    """After re-setting, counter should be 0."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    cache[1]
    cache[1] = 2
    cache[1]
    assert cache._LFUCache__counter[1] == 1

def prop_lfu_popitem_returns_correct_key_value(r):
    """popitem should return the evicted key and value."""
    cache = LFUCache(maxsize=2)
    cache[1] = 100
    cache[2] = 200
    cache[3] = 300
    key, value = cache.popitem()
    assert key == 1, 'Should evict key 1 (least frequent)'
    assert value == 100, 'Should return value 100'

def prop_lfu_counter_with_zero_values(r):
    """Counter should handle zero frequency correctly."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[4] = 4
    assert 1 not in cache
    assert 2 in cache
    assert 3 in cache
    assert 4 in cache

def test_prop_lfu_counter_with_large_frequency_gap_seed0():
    prop_lfu_counter_with_large_frequency_gap(random.Random(0))

def test_prop_lfu_counter_with_large_frequency_gap_seed1():
    prop_lfu_counter_with_large_frequency_gap(random.Random(1))
