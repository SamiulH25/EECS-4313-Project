"""Tests for LFUCache bugs: counter initialization, increment logic, and eviction order."""
from cachetools import *
from cachetools import LFUCache
import pytest
import random
from hypothesis import given, strategies as st

def test_lfu_popitem_returns_least_frequent():
    """popitem should return the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(3):
        _ = cache['a']
    for _ in range(2):
        _ = cache['b']
    key, value = cache.popitem()
    assert key == 'c', f"Expected 'c', got {key}"

def test_lfu_popitem_with_mixed_frequencies():
    """popitem should correctly identify least frequent among mixed frequencies."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['d'] = 4
    cache['e'] = 5
    for _ in range(5):
        _ = cache['a']
    for _ in range(3):
        _ = cache['b']
    key, value = cache.popitem()
    assert key in ['c', 'd', 'e'], f'Expected c, d, or e, got {key}'

def prop_lfu_counter_new_items_start_at_zero(r):
    """New items should have counter 0, not -1."""
    cache = LFUCache(maxsize=10)
    for _ in range(10):
        key = r.randint(1, 100)
        cache[key] = r.randint(1, 100)
        assert cache._LFUCache__counter[key] == 0, f'Counter should be 0, got {cache._LFUCache__counter[key]}'

def prop_lfu_counter_increments_on_get(r):
    """Counter should increment on each get."""
    cache = LFUCache(maxsize=10)
    for _ in range(10):
        key = r.randint(1, 100)
        cache[key] = r.randint(1, 100)
        for _ in range(5):
            _ = cache[key]
            assert cache._LFUCache__counter[key] == _ + 1, f'Counter should be {_ + 1}, got {cache._LFUCache__counter[key]}'

def prop_lfu_counter_resets_on_setitem(r):
    """Setting an existing item should reset its counter to 0."""
    cache = LFUCache(maxsize=10)
    for _ in range(10):
        key = r.randint(1, 100)
        cache[key] = r.randint(1, 100)
        cache[key] = r.randint(1, 100)
        assert cache._LFUCache__counter[key] == 0, f'Counter should be 0, got {cache._LFUCache__counter[key]}'

def prop_lfu_popitem_returns_least_frequent(r):
    """popitem should return the least frequently used item."""
    cache = LFUCache(maxsize=5)
    for _ in range(10):
        key = r.randint(1, 100)
        cache[key] = r.randint(1, 100)
        for _ in range(r.randint(1, 5)):
            _ = cache[key]
    if len(cache) > 0:
        min_counter = min(cache._LFUCache__counter.values())
        keys_with_min = [k for k in cache._LFUCache__counter if cache._LFUCache__counter[k] == min_counter]
        key, value = cache.popitem()
        assert cache._LFUCache__counter[key] == min_counter, f'Should return key with min counter {min_counter}, got {cache._LFUCache__counter[key]}'
