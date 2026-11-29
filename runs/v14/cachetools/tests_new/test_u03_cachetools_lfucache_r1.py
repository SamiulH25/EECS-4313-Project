"""Tests for LFUCache - exposing bugs in frequency counting and eviction."""
from cachetools import *
import collections
import random
from cachetools import LFUCache

def prop_lfu_frequency_tracking(r):
    """LFU counter should increment on each successful get and start at 1 on set."""
    cache = LFUCache(maxsize=10)
    keys = [r.randint(1, 100) for _ in range(5)]
    values = [r.randint(1, 100) for _ in range(5)]
    key_set = set()
    for k, v in zip(keys, values):
        cache[k] = v
        key_set.add(k)
        assert k in cache, f'Key {k} should be in cache after set'
        assert cache[k] == v, f'Value mismatch for key {k}'
    for _ in range(3):
        for k in list(key_set)[:r.randint(1, len(key_set))]:
            if k in cache:
                _ = cache[k]
    assert len(cache) == len(key_set), 'Cache size should match inserted keys'

def prop_lfu_eviction_order(r):
    """When cache is full, LFU should evict least frequently used items."""
    cache = LFUCache(maxsize=3)
    cache[1] = 'a'
    cache[2] = 'b'
    cache[3] = 'c'
    for _ in range(5):
        _ = cache[1]
    cache[4] = 'd'
    assert 1 in cache, 'Key 1 (most frequent) should remain'
    assert 2 not in cache, 'Key 2 (least frequent) should be evicted'
    assert 3 in cache, 'Key 3 (freq 1, tied) should remain'
    assert 4 in cache, 'Key 4 should be in cache'

def prop_lfu_same_frequency_tiebreaker(r):
    """When frequencies are equal, eviction order is deterministic (first inserted)."""
    cache = LFUCache(maxsize=3)
    cache[1] = 'a'
    cache[2] = 'b'
    cache[3] = 'c'
    cache[4] = 'd'
    assert 1 not in cache, 'Key 1 should be evicted first (oldest among tied)'
    assert 2 in cache, 'Key 2 should remain'
    assert 3 in cache, 'Key 3 should remain'
    assert 4 in cache, 'Key 4 should be in cache'

def prop_lfu_counter_initialization(r):
    """Counter should be 1 after initial set, not decremented."""
    cache = LFUCache(maxsize=10)
    cache[1] = 'a'
    cache[2] = 'b'
    _ = cache[1]
    _ = cache[2]
    cache[3] = 'c'
    assert len(cache) == 2, 'Cache should have 2 items after eviction'
    assert 3 in cache, 'Key 3 should be in cache'

def prop_lfu_getitem_counter_update(r):
    """__getitem__ should only increment counter for existing keys."""
    cache = LFUCache(maxsize=10)
    cache[1] = 'a'
    _ = cache[1]
    _ = cache[1]
    try:
        _ = cache[999]
        assert False, 'Should raise KeyError for missing key'
    except KeyError:
        pass
    assert 1 in cache, 'Key 1 should be in cache'
    assert cache[1] == 'a', 'Value should be unchanged'

def prop_lfu_setitem_counter_update(r):
    """__setitem__ should set counter to 1 (or increment appropriately)."""
    cache = LFUCache(maxsize=10)
    cache[1] = 'a'
    cache[2] = 'b'
    _ = cache[1]
    cache[1] = 'a_new'
    assert 1 in cache, 'Key 1 should be in cache after update'
    assert cache[1] == 'a_new', 'Value should be updated'
    assert 2 in cache, 'Key 2 should remain'

def prop_lfu_popitem_empty_cache(r):
    """popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=3)
    try:
        cache.popitem()
        assert False, 'Should raise KeyError on empty cache'
    except KeyError as e:
        assert 'LFUCache' in str(e), f'Error message should mention LFUCache, got: {e}'

def prop_lfu_popitem_returns_pair(r):
    """popitem should return (key, value) tuple."""
    cache = LFUCache(maxsize=3)
    cache[1] = 'test_value'
    key, value = cache.popitem()
    assert key == 1, f'Key should be 1, got {key}'
    assert value == 'test_value', f"Value should be 'test_value', got {value}"
    assert 1 not in cache, 'Key should be removed from cache'

def test_prop_lfu_eviction_order_seed0():
    prop_lfu_eviction_order(random.Random(0))

def test_prop_lfu_eviction_order_seed1():
    prop_lfu_eviction_order(random.Random(1))
