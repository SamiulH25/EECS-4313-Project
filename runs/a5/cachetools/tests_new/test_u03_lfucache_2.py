from cachetools import *
import pytest
from cachetools import LFUCache

def test_lfu_popitem_with_access_pattern():
    """Test that popitem correctly identifies least frequently used items."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    cache.popitem()
    assert 'a' in cache
    assert 'b' not in cache

def test_lfu_popitem_with_different_access():
    """Test with different access patterns."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']
    cache['a']
    cache['b']
    cache.popitem()
    assert 'c' not in cache
    assert 'a' in cache
    assert 'b' in cache

def test_lfu_popitem_most_used():
    """Test that most used items are kept."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    for _ in range(10):
        cache['a']
    cache.popitem()
    assert 'a' in cache
    assert 'b' not in cache
