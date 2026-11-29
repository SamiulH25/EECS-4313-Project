from cachetools import *
from cachetools import LFUCache

def test_lfu_popitem_least_frequent():
    """Test that LFUCache pops the least frequently used item."""
    c = LFUCache(maxsize=2)
    c[1] = 1
    c[2] = 2
    _ = c[1]
    _ = c[1]
    _ = c[2]
    key, value = c.popitem()
    assert key == 2
    assert value == 2
    assert 1 in c

def test_lfu_counter_with_getsizeof():
    """Test LFUCache with custom getsizeof."""
    c = LFUCache(maxsize=2, getsizeof=lambda x: 1)
    c[1] = 1
    c[2] = 2
    _ = c[1]
    _ = c[1]
    _ = c[2]
    key, value = c.popitem()
    assert key == 2
