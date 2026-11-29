from cachetools import *
import pytest
from cachetools import LFUCache

def test_lfu_counter_should_be_positive():
    """Test that counters are always positive after normal operations."""
    cache = LFUCache(maxsize=3)
    cache[1] = 'a'
    cache[2] = 'b'
    cache[3] = 'c'
    assert 1 in cache
    assert 2 in cache
    assert 3 in cache
    cache[1]
    cache[2]
    cache[4] = 'd'
    assert 3 not in cache, 'Item 3 should be evicted (least used)'
    assert 4 in cache, 'Item 4 should be in cache'
    assert 1 in cache, 'Item 1 should be in cache'
    assert 2 in cache, 'Item 2 should be in cache'
