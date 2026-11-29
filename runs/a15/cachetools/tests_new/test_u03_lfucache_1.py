from cachetools import *
from cachetools import LFUCache

def test_lfu_popitem_returns_least_frequent():
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    _ = cache[1]
    _ = cache[1]
    key, value = cache.popitem()
    assert key in (2, 3)
    assert value in (2, 3)
