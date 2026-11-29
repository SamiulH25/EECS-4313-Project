from cachetools import Cache
from cachetools import *
from cachetools import LRUCache

def test_cache_setitem_maxsize_boundary_size2_item2_reduced():
    """Test boundary with size 2 items, adding another size 2 item (evicts one)."""
    cache = LRUCache(maxsize=10)
    for i in range(4):
        cache[i] = i * 2
    assert len(cache) == 4
    assert cache.currsize == 8
    cache[4] = 4
    assert cache.currsize == 10
    assert len(cache) == 5

def test_cache_setitem_maxsize_boundary_size2_item2():
    """Test boundary with size 2 items, adding another size 2 item (evicts one)."""
    cache = LRUCache(maxsize=10)
    for i in range(5):
        cache[i] = i * 2
    assert len(cache) == 5
    assert cache.currsize == 10
    cache[5] = 5
    assert cache.currsize == 10
    assert len(cache) == 5

def test_cache_setitem_maxsize_boundary_size2_item():
    """Test boundary with size 2 items, adding another size 2 item."""
    cache = LRUCache(maxsize=10)
    for i in range(5):
        cache[i] = i * 2
    assert len(cache) == 5
    assert cache.currsize == 10
    cache[5] = 5
    assert cache.currsize == 10

def test_cache_setitem_maxsize_boundary_size2():
    """Test boundary with size 2 items."""
    cache = LRUCache(maxsize=10)
    for i in range(5):
        cache[i] = i * 2
    assert len(cache) == 5
    cache[5] = 5
    assert cache.currsize == 10
