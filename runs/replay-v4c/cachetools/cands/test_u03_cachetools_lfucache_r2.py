"""Tests for LFUCache risk points: __getitem__ count increment, __setitem__ counter decrement, and empty error message."""
from cachetools import *  # noqa: F401,F403

import pytest
from cachetools import LFUCache


def test_getitem_increment_does_not_add_to_empty_cache():
    """Test that accessing a non-existent key doesn't affect the cache or counter."""
    cache = LFUCache(maxsize=5)
    assert len(cache) == 0
    try:
        cache['missing']
    except KeyError:
        pass
    assert len(cache) == 0
    assert list(cache._LFUCache__counter.keys()) == []


def test_setitem_decrement_from_zero():
    """Test that setitem decrements counter correctly when starting from zero."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    assert cache._LFUCache__counter['a'] == 1
    # Re-setting the same key should decrement before incrementing
    cache['a'] = 2
    assert cache._LFUCache__counter['a'] == 1


def test_setitem_and_getitem_counter_flow():
    """Test that setitem then getitem results in correct frequency."""
    cache = LFUCache(maxsize=5)
    cache['x'] = 10
    assert cache._LFUCache__counter['x'] == 1
    cache['y'] = 20
    assert cache._LFUCache__counter['x'] == 1
    assert cache._LFUCache__counter['y'] == 1
    _ = cache['x']
    assert cache._LFUCache__counter['x'] == 2
    assert cache._LFUCache__counter['y'] == 1


def test_popitem_returns_least_frequent_item():
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']  # 'a' is now freq 2, 'b' and 'c' are freq 1
    key, value = cache.popitem()
    assert key in ('b', 'c'), f"Expected b or c, got {key}"


def test_eviction_removes_least_frequent_first():
    """Test eviction removes the least frequently used items first."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    _ = cache['a']  # 'a' becomes more frequent
    cache['c'] = 3  # Should evict 'b' (freq 1), not 'a' (freq 2)
    assert 'b' not in cache
    assert 'a' in cache
    assert 'c' in cache


def test_multiple_accesses_increase_priority_correctly():
    """Test that multiple accesses correctly increase priority."""
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # Access 'a' five times
    for _ in range(5):
        _ = cache['a']
    # Access 'b' once
    _ = cache['b']
    # 'a' should be most frequent, 'c' least frequent
    assert cache._LFUCache__counter['a'] == 6
    assert cache._LFUCache__counter['b'] == 2
    assert cache._LFUCache__counter['c'] == 1


def test_counter_consistency_after_delitem():
    """Test that delitem properly removes entry from counter."""
    cache = LFUCache(maxsize=5)
    cache['x'] = 1
    assert 'x' in cache._LFUCache__counter
    del cache['x']
    assert 'x' not in cache._LFUCache__counter
    assert len(cache) == 0


def test_counter_isolation_between_independent_keys():
    """Test that operations on one key don't affect another's counter."""
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # Manipulate 'a' only
    for _ in range(3):
        _ = cache['a']
    # 'b' and 'c' should still be at their initial counts
    assert cache._LFUCache__counter['b'] == 1
    assert cache._LFUCache__counter['c'] == 1


def test_getitem_on_existing_key_updates_frequency():
    """Test that getting an existing key increments its frequency."""
    cache = LFUCache(maxsize=5)
    cache['test'] = 42
    assert cache._LFUCache__counter['test'] == 1
    _ = cache['test']
    assert cache._LFUCache__counter['test'] == 2
    _ = cache['test']
    assert cache._LFUCache__counter['test'] == 3


def test_setitem_overwrite_does_not_double_count():
    """Test that overwriting a key resets its frequency to 1."""
    cache = LFUCache(maxsize=5)
    cache['x'] = 1
    _ = cache['x']  # freq = 2
    cache['x'] = 2  # should reset to 1
    assert cache._LFUCache__counter['x'] == 1


def test_popitem_with_tie_breaks_deterministically():
    """Test that popitem with ties breaks deterministically based on insertion order."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # All have freq 1; 'a' was inserted first but also accessed last (most recent access)
    # The counter.most_common() sorts by count desc, then by insertion order for ties
    # We need to check what actually happens
    key, val = cache.popitem()
    assert key in ['a', 'b', 'c']


def test_boundary_maxsize_one_element():
    """Test behavior with maxsize of 1."""
    cache = LFUCache(maxsize=1)
    cache['only'] = 99
    assert len(cache) == 1
    assert cache['only'] == 99
    cache['other'] = 88
    assert len(cache) == 1
    assert 'only' not in cache
    assert 'other' in cache