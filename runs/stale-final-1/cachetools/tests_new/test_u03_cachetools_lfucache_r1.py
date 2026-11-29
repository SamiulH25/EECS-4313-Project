from cachetools import *
import pytest
import random
from collections import Counter
from cachetools import LFUCache

def prop_lfu_counter_starts_at_one(r):
    """When setting a new key, its counter should start at 1, not 0 or negative."""
    cache = LFUCache(maxsize=10)
    keys = list(r.sample(range(1000), r.randint(1, 10)))
    for key in keys:
        cache[key] = r.randint(0, 100)
        assert cache._LFUCache__counter[key] == 1, f'Counter for new key {key} should be 1, got {cache._LFUCache__counter[key]}'

def prop_lfu_counter_increments_on_get(r):
    """Accessing a key should increment its frequency counter by exactly 1."""
    cache = LFUCache(maxsize=10)
    cache[1] = 100
    assert cache._LFUCache__counter[1] == 1
    for _ in range(r.randint(1, 20)):
        cache[1]
    assert cache._LFUCache__counter[1] == 1 + r.randint(1, 20), f'Counter should be {1 + r.randint(1, 20)}, got {cache._LFUCache__counter[1]}'

def prop_lfu_counter_decrements_on_set(r):
    """Setting a key that already exists should increment its counter (not decrement)."""
    cache = LFUCache(maxsize=10)
    cache[1] = 100
    assert cache._LFUCache__counter[1] == 1
    cache[1] = 200
    assert cache._LFUCache__counter[1] == 2, f'Counter should be 2 after setting existing key, got {cache._LFUCache__counter[1]}'

def prop_lfu_popitem_returns_least_frequent(r):
    """popitem should return the least frequently used item."""
    cache = LFUCache(maxsize=3)
    keys = list(range(5))
    for k in keys:
        cache[k] = k * 10
    for _ in range(1):
        cache[0]
    for _ in range(2):
        cache[1]
    for _ in range(3):
        cache[2]
    for _ in range(4):
        cache[3]
    for _ in range(5):
        cache[4]
    assert 0 in cache
    assert 1 in cache
    key, _ = cache.popitem()
    assert key == 0, f'Expected key 0 (least frequent), got {key}'

def prop_lfu_popitem_with_equal_counts(r):
    """When counts are equal, popitem should return some item (deterministic order)."""
    cache = LFUCache(maxsize=2)
    cache[1] = 1
    cache[2] = 2
    key, _ = cache.popitem()
    assert key in [1, 2], f'Expected 1 or 2, got {key}'

def prop_lfu_getitem_does_not_count_missing(r):
    """Accessing a non-existent key should not increment counter or add to cache."""
    cache = LFUCache(maxsize=10)
    assert 1 not in cache
    try:
        cache[1]
    except KeyError:
        pass
    assert 1 not in cache
    assert 1 not in cache._LFUCache__counter

def prop_lfu_contains_agrees_with_getitem(r):
    """k in cache should agree with cache[k] succeeding."""
    cache = LFUCache(maxsize=10)
    keys = list(r.sample(range(1000), r.randint(1, 15)))
    for k in keys:
        cache[k] = r.randint(0, 100)
    for k in keys:
        try:
            cache[k]
            reachable = True
        except KeyError:
            reachable = False
        assert (k in cache) == reachable, f'Containment mismatch for {k}'

def prop_lfu_len_agrees_with_list_len(r):
    """len(cache) should equal len(list(cache))."""
    cache = LFUCache(maxsize=10)
    keys = list(r.sample(range(1000), r.randint(1, 10)))
    for k in keys:
        cache[k] = r.randint(0, 100)
    assert len(cache) == len(list(cache)), f'len mismatch: {len(cache)} vs {len(list(cache))}'

def prop_lfu_setitem_counter_increments(r):
    """Setting an existing key should increment its counter."""
    cache = LFUCache(maxsize=10)
    cache[1] = 100
    assert cache._LFUCache__counter[1] == 1
    cache[1] = 200
    assert cache._LFUCache__counter[1] == 2

def prop_lfu_getitem_counter_increments_correctly(r):
    """Multiple gets should increment counter by exactly the number of gets."""
    cache = LFUCache(maxsize=10)
    cache[1] = 100
    assert cache._LFUCache__counter[1] == 1
    n = r.randint(1, 20)
    for _ in range(n):
        cache[1]
    assert cache._LFUCache__counter[1] == n + 1

def prop_lfu_empty_popitem_raises_keyerror(r):
    """popitem on empty cache should raise KeyError."""
    cache = LFUCache(maxsize=10)
    with pytest.raises(KeyError):
        cache.popitem()

def prop_lfu_new_item_evicts_least_frequent(r):
    """When cache is full, new item should evict least frequently used."""
    cache = LFUCache(maxsize=3)
    for k in range(3):
        cache[k] = k * 10
    cache[3] = 30
    remaining = list(cache.keys())
    assert 3 in remaining
    assert len(remaining) == 3
    assert 0 not in remaining or 1 not in remaining or 2 not in remaining

def prop_lfu_counter_resets_on_new_key(r):
    """Setting a new key should reset its counter to 1, not accumulate."""
    cache = LFUCache(maxsize=10)
    cache[1] = 100
    assert cache._LFUCache__counter[1] == 1
    cache[1] = 200
    assert cache._LFUCache__counter[1] == 2

def prop_lfu_boundary_maxsize_one(r):
    """Cache with maxsize=1 should work correctly."""
    cache = LFUCache(maxsize=1)
    cache[1] = 100
    assert len(cache) == 1
    assert cache[1] == 100
    cache[2] = 200
    assert len(cache) == 1
    assert 2 in cache
    assert 1 not in cache

def prop_lfu_counter_does_not_count_misses(r):
    """Counter should not count keys that are not in cache."""
    cache = LFUCache(maxsize=10)
    cache[1] = 100
    try:
        cache[999]
    except KeyError:
        pass
    assert 999 not in cache._LFUCache__counter
    assert 1 in cache._LFUCache__counter
    assert cache._LFUCache__counter[1] == 1

def prop_lfu_multiple_keys_with_different_counts(r):
    """Items with different counts should be evicted in correct order."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[1]
    cache[1]
    cache[4] = 4
    remaining = list(cache.keys())
    assert 4 in remaining
    assert 1 in remaining
    assert 2 not in remaining or 3 not in remaining

def test_prop_lfu_multiple_keys_with_different_counts_seed0():
    prop_lfu_multiple_keys_with_different_counts(random.Random(0))

def test_prop_lfu_multiple_keys_with_different_counts_seed1():
    prop_lfu_multiple_keys_with_different_counts(random.Random(1))
