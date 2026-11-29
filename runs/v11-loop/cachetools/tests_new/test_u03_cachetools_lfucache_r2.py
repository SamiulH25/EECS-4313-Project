"""Tests for LFUCache frequency counter and eviction logic."""
from cachetools import *
import collections
import random
from hypothesis import given, settings
import pytest
from cachetools import LFUCache

def prop_lfu_new_item_counter_starts_at_one(r):
    """New items should start with frequency 1, not -1."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = r.randint(0, 100)
    assert cache._LFUCache__counter[key] == 1, f'New item counter should be 1, got {cache._LFUCache__counter[key]}'

def prop_lfu_getitem_increments_counter(r):
    """Accessing an item should increment its frequency counter."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    value = r.randint(0, 100)
    cache[key] = value
    _ = cache[key]
    assert cache._LFUCache__counter[key] == 2, f'After first get, counter should be 2, got {cache._LFUCache__counter[key]}'
    _ = cache[key]
    assert cache._LFUCache__counter[key] == 3, f'After second get, counter should be 3, got {cache._LFUCache__counter[key]}'

def prop_lfu_popitem_returns_least_frequent(r):
    """popitem should return the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        _ = cache['a']
    _ = cache['b']
    key, _ = cache.popitem()
    assert key == 'c', f"Least frequent 'c' should be evicted, got {key}"

def prop_lfu_counter_not_empty_after_set(r):
    """Counter should not be empty after setting an item."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = r.randint(0, 100)
    assert len(cache._LFUCache__counter) == 1, f'Counter should have 1 item, got {len(cache._LFUCache__counter)}'
    assert cache._LFUCache__counter[key] == 1, f'Counter value should be 1, got {cache._LFUCache__counter[key]}'

def prop_lfu_setitem_does_not_decrement_counter(r):
    """Setting an item should not decrement the counter (new items start at 1)."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = r.randint(0, 100)
    assert cache._LFUCache__counter[key] == 1, f'Counter should be 1 after set, got {cache._LFUCache__counter[key]}'

def prop_lfu_eviction_order_matches_frequency(r):
    """Items with lower frequency should be evicted before higher frequency items."""
    cache = LFUCache(maxsize=3)
    cache['x'] = 1
    cache['y'] = 2
    cache['z'] = 3
    for _ in range(10):
        _ = cache['x']
    _ = cache['y']
    key, _ = cache.popitem()
    assert key == 'z', f"Least frequent 'z' should be evicted first, got {key}"
    key, _ = cache.popitem()
    assert key == 'y', f"Least frequent 'y' should be evicted next, got {key}"
    key, _ = cache.popitem()
    assert key == 'x', f"Most frequent 'x' should be evicted last, got {key}"

def prop_lfu_counter_matches_len(r):
    """Counter length should match cache size."""
    cache = LFUCache(maxsize=10)
    for i in range(5):
        cache[f'key{i}'] = i
    assert len(cache._LFUCache__counter) == 5, f'Counter len {len(cache._LFUCache__counter)} should match cache size'
    del cache['key0']
    assert len(cache._LFUCache__counter) == 4, f'Counter len should be 4 after del'

def prop_lfu_most_common_gets_least_frequent(r):
    """popitem uses most_common(1) but we need least common."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(10):
        _ = cache['a']
    key, _ = cache.popitem()
    assert key != 'a', f"Should not evict most frequent 'a', got {key}"

def prop_lfu_empty_cache_popitem_raises(r):
    """Empty cache popitem should raise KeyError."""
    cache = LFUCache(maxsize=5)
    with pytest.raises(KeyError):
        cache.popitem()

def prop_lfu_contains_agrees_with_getitem(r):
    """'key in cache' should agree with whether getitem succeeds."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    try:
        _ = cache[key]
        reachable = True
    except KeyError:
        reachable = False
    assert (key in cache) == reachable, f"'key in cache' ({key in cache}) should match getitem reachable ({reachable})"

def prop_lfu_delitem_removes_from_counter(r):
    """delitem should remove the key from counter."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = r.randint(0, 100)
    assert key in cache._LFUCache__counter
    del cache[key]
    assert key not in cache._LFUCache__counter, f'Key should be removed from counter after del'

def prop_lfu_counter_stays_positive_after_del(r):
    """Counter values should stay positive after delitem."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = r.randint(0, 100)
    for _ in range(5):
        _ = cache[key]
    assert cache._LFUCache__counter[key] > 0, f'Counter should be positive, got {cache._LFUCache__counter[key]}'
    del cache[key]
    assert key not in cache._LFUCache__counter

def prop_lfu_multiple_items_same_frequency(r):
    """Multiple items with same frequency should be evicted in some order."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    key, _ = cache.popitem()
    assert key in ('a', 'b'), f"Should evict 'a' or 'b', got {key}"

def prop_lfu_access_after_set_increments_counter(r):
    """Accessing an item after set should increment counter."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = r.randint(0, 100)
    assert cache._LFUCache__counter[key] == 1
    _ = cache[key]
    assert cache._LFUCache__counter[key] == 2, f'Counter should be 2 after get, got {cache._LFUCache__counter[key]}'

def prop_lfu_setitem_with_existing_key(r):
    """Setting an existing key should not reset counter."""
    cache = LFUCache(maxsize=5)
    key = str(r.randint(0, 100))
    cache[key] = 1
    for _ in range(3):
        _ = cache[key]
    assert cache._LFUCache__counter[key] == 4, f'Counter should be 4, got {cache._LFUCache__counter[key]}'
    cache[key] = 999
    assert cache._LFUCache__counter[key] == 4, f'Counter should stay 4 after set, got {cache._LFUCache__counter[key]}'

def prop_lfu_full_cache_eviction_order(r):
    """When cache is full, least frequent should be evicted."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(10):
        _ = cache['a']
    cache['d'] = 4
    assert 'a' in cache, f"'a' should still be in cache after eviction"
    assert 'b' not in cache or 'c' not in cache, f"One of 'b' or 'c' should be evicted"

def prop_lfu_counter_does_not_decrement_on_setitem(r):
    """Counter should never be negative after setitem."""
    cache = LFUCache(maxsize=5)
    for i in range(5):
        key = str(i)
        cache[key] = i
    for key in cache._LFUCache__counter:
        assert cache._LFUCache__counter[key] >= 1, f"Counter for '{key}' should be >= 1, got {cache._LFUCache__counter[key]}"

def test_prop_lfu_popitem_returns_least_frequent_seed0():
    prop_lfu_popitem_returns_least_frequent(random.Random(0))

def test_prop_lfu_popitem_returns_least_frequent_seed1():
    prop_lfu_popitem_returns_least_frequent(random.Random(1))

def test_prop_lfu_eviction_order_matches_frequency_seed0():
    prop_lfu_eviction_order_matches_frequency(random.Random(0))

def test_prop_lfu_eviction_order_matches_frequency_seed1():
    prop_lfu_eviction_order_matches_frequency(random.Random(1))

def test_prop_lfu_most_common_gets_least_frequent_seed0():
    prop_lfu_most_common_gets_least_frequent(random.Random(0))

def test_prop_lfu_most_common_gets_least_frequent_seed1():
    prop_lfu_most_common_gets_least_frequent(random.Random(1))

def test_prop_lfu_full_cache_eviction_order_seed0():
    prop_lfu_full_cache_eviction_order(random.Random(0))

def test_prop_lfu_full_cache_eviction_order_seed1():
    prop_lfu_full_cache_eviction_order(random.Random(1))
