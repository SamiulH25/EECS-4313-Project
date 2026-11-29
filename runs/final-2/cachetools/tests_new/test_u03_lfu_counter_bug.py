from cachetools import *
from cachetools import LFUCache

def test_lfu_popitem_returns_least_used():
    """Test that popitem returns the least frequently used item"""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']
    cache['a']
    cache['b']
    key, value = cache.popitem()
    assert key == 'c', f"Expected 'c' to be popped first (least used), got '{key}'"
