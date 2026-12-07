"""Test u03_cachetools_lfucache - LFU cache frequency counting"""
from cachetools import *
import pytest
from cachetools import LFUCache

def test_lfu_counter_increment_on_get():
    """Test that __getitem__ increments the frequency counter."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    _ = cache['a']
    _ = cache['a']
    _ = cache['b']
    cache.popitem()
    assert 'b' not in cache, "b should be evicted (count=1 < a's count=2)"
    assert 'a' in cache, 'a should still be in cache'

def test_lfu_evicts_least_frequently_used():
    """Test that LFU evicts the item with lowest frequency count."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    for _ in range(10):
        _ = cache['a']
    _ = cache['b']
    cache['c'] = 3
    assert 'b' not in cache, 'b should be evicted (least frequently used)'
    assert 'a' in cache, 'a should still be in cache'
    assert 'c' in cache, 'c should be in cache'
