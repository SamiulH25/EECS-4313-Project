from cachetools import *
import pytest
from cachetools import LFUCache

def test_lfu_counter_on_new_item():
    """Test that a new item gets counter=1."""
    cache = LFUCache(maxsize=3)
    cache[1] = 'a'
    cache[2] = 'b'
    cache[1]
    cache[3] = 'c'
    cache[1]
    cache[4] = 'd'
    assert 1 in cache, 'Item 1 should be in cache'
    assert 4 in cache, 'Item 4 should be in cache'

def test_lfu_counter_accumulation():
    """Test that counter accumulates correctly."""
    cache = LFUCache(maxsize=5)
    for i in range(5):
        cache[i] = str(i)
    cache[0]
    cache[0]
    cache[1]
    cache[2]
    cache[5] = '5'
    assert 0 in cache, 'Item 0 should be in cache'
    assert 5 in cache, 'Item 5 should be in cache'
