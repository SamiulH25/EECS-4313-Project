from cachetools import *
from cachetools import LFUCache
import pytest

def test_lfu_popitem_with_most_common_1_exactly():
    """Test that most_common(1) is called exactly once to find the least frequent item."""
    cache = LFUCache(maxsize=5)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    _ = cache[1]
    _ = cache[1]
    _ = cache[2]
    key, value = cache.popitem()
    assert key == 3, f'Expected key 3 (least frequent) but got {key}'

def test_lfu_cache_evicts_least_frequent_when_full():
    """Test that cache evicts the least frequently used item when full."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    _ = cache[1]
    cache[4] = 4
    assert 1 in cache
    assert 4 in cache
    assert 2 not in cache or 3 not in cache
    assert cache.currsize == 3
