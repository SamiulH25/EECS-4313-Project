from cachetools import *
import pytest
from cachetools import LFUCache

def test_lfu_popitem_evicts_least_frequent():
    """Test that popitem evicts the least frequently used item."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    cache.popitem()
    assert 'b' not in cache, "Expected 'b' to be evicted (least frequent)"
    assert 'a' in cache, "Expected 'a' to remain (more frequent)"

def test_lfu_getitem_accesses():
    """Test that accessing items changes their priority."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']
    cache.popitem()
    assert 'b' not in cache
    assert 'a' in cache
    assert 'c' in cache
