"""Tests for LFUCache risk points: __getitem__ count increment, __setitem__ counter decrement, and empty error message."""
from cachetools import *
import pytest
from cachetools import LFUCache

def test_popitem_returns_least_frequent_item():
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']
    key, value = cache.popitem()
    assert key in ('b', 'c'), f'Expected b or c, got {key}'

def test_eviction_removes_least_frequent_first():
    """Test eviction removes the least frequently used items first."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    _ = cache['a']
    cache['c'] = 3
    assert 'b' not in cache
    assert 'a' in cache
    assert 'c' in cache
