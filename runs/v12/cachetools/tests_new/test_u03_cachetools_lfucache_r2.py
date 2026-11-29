"""Tests for LFUCache focusing on frequency counter updates and eviction."""
from cachetools import *
import collections
import random
from cachetools import LFUCache

def prop_lfu_setitem_initializes_counter_to_one(r):
    """When setting a new item, the counter should start at 1 (not -1)."""
    cache = LFUCache(maxsize=5)
    for _ in range(100):
        key = r.randint(0, 1000)
        value = r.randint(0, 1000)
        cache[key] = value
        assert cache._LFUCache__counter[key] == 1, f'Expected counter 1 for new key {key}, got {cache._LFUCache__counter[key]}'

def prop_lfu_getitem_increments_counter(r):
    """Accessing an item increments its counter by exactly 1."""
    cache = LFUCache(maxsize=5)
    cache[1] = 100
    assert cache._LFUCache__counter[1] == 1
    for _ in range(50):
        key = r.randint(0, 1000)
        if key in cache:
            cache[key]
            assert cache._LFUCache__counter[key] == 1 + r.randint(0, 10), f'Counter should have increased'

def prop_lfu_popitem_evicts_least_frequent(r):
    """popitem should evict the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(10):
        cache['a']
    key, value = cache.popitem()
    assert key in ('b', 'c'), f'Expected to evict least frequent (b or c), got {key}'

def prop_lfu_counter_after_multiple_setitem(r):
    """After multiple setitem calls, counter should reflect access history."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    assert cache._LFUCache__counter[1] == 1
    assert cache._LFUCache__counter[2] == 1
    assert cache._LFUCache__counter[3] == 1
    for _ in range(5):
        cache[1]
    assert cache._LFUCache__counter[1] == 6, f'Expected 6, got {cache._LFUCache__counter[1]}'

def prop_lfu_setitem_getitem_counter_sequence(r):
    """Sequence of setitem then getitem should result in counter 1 then incremented."""
    cache = LFUCache(maxsize=5)
    key = r.randint(0, 100)
    cache[key] = r.randint(0, 100)
    assert cache._LFUCache__counter[key] == 1, f'New item should have counter 1, got {cache._LFUCache__counter[key]}'
    cache[key]
    assert cache._LFUCache__counter[key] == 2, f'After getitem, counter should be 2, got {cache._LFUCache__counter[key]}'

def prop_lfu_counter_matches_access_count(r):
    """Counter value should equal number of times item was accessed (after initialization)."""
    cache = LFUCache(maxsize=10)
    items = [r.randint(0, 1000) for _ in range(10)]
    for item in items:
        cache[item] = item * 2
    for item in items:
        access_count = 0
        while item in cache:
            cache[item]
            access_count += 1
            if access_count > 5:
                break
        assert cache._LFUCache__counter[item] == access_count + 1, f'Counter mismatch for {item}: expected {access_count + 1}, got {cache._LFUCache__counter[item]}'

def prop_lfu_popitem_with_ties(r):
    """When multiple items have same frequency, popitem should evict one of them."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    key, value = cache.popitem()
    assert key in cache._LFUCache__counter, f'Evicted key {key} should be in counter'
    assert key in ('a', 'b', 'c'), f'Evicted key should be one of the original items'

def prop_lfu_counter_total_matches_cache_size(r):
    """Total counter entries should match cache size."""
    cache = LFUCCache(maxsize=5)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    assert len(cache._LFUCache__counter) == 3

def prop_lfu_empty_cache_popitem_raises(r):
    """popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=5)
    try:
        cache.popitem()
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def test_lfu_eviction_order_with_frequencies():
    """Test that LFU evicts least frequently used, not most."""
    cache = LFUCache(maxsize=3)
    cache['x'] = 1
    cache['y'] = 2
    cache['z'] = 3
    for _ in range(10):
        cache['x']
    evicted_key, _ = cache.popitem()
    assert evicted_key != 'x', f'Should not evict most frequent item x, evicted {evicted_key}'

def test_lfu_counter_with_same_frequency_items():
    """Test behavior when multiple items have same frequency."""
    cache = LFUCache(maxsize=4)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4
    for _ in range(3):
        cache['a']
    for _ in range(3):
        cache['b']
    evicted_key, _ = cache.popitem()
    assert evicted_key in ('c', 'd'), f'Should evict least frequent (c or d), got {evicted_key}'

def test_prop_lfu_popitem_evicts_least_frequent_seed0():
    prop_lfu_popitem_evicts_least_frequent(random.Random(0))

def test_prop_lfu_popitem_evicts_least_frequent_seed1():
    prop_lfu_popitem_evicts_least_frequent(random.Random(1))
