from cachetools import Cache
from cachetools import *
from cachetools import LRUCache

def test_cache_setitem_maxsize_boundary_size2_item2_reduced():
    """Test boundary where total size equals maxsize exactly, with size 2 items, second item reduced."""
    cache = LRUCache(maxsize=20)
    for i in range(10):
        cache[i] = i * 2
    assert len(cache) == 10
    assert cache.currsize == 20
    cache[10] = 10 * 2
    assert len(cache) == 10
    assert cache.currsize == 20

def test_cache_setitem_maxsize_boundary_size2_item2():
    """Test boundary where total size equals maxsize exactly, with size 2 items, second item."""
    cache = LRUCache(maxsize=20)
    for i in range(10):
        cache[i] = i * 2
    assert len(cache) == 10
    assert cache.currsize == 20
    cache[10] = 10 * 2
    assert len(cache) == 10
    assert cache.currsize == 20

def test_cache_setitem_maxsize_boundary_size2():
    """Test boundary where total size equals maxsize exactly, with size 2 items."""
    cache = LRUCache(maxsize=20)
    for i in range(10):
        cache[i] = i * 2
    assert len(cache) == 10
    assert cache.currsize == 20
    cache[10] = 10 * 2
    assert len(cache) == 10
    assert cache.currsize == 20

def test_cache_setitem_maxsize_boundary_size2_item2_reduced():
    """Test boundary where total size equals maxsize exactly, with size 2 items, second item reduced."""
    cache = LRUCache(maxsize=20)
    for i in range(10):
        cache[i] = i * 2
    assert len(cache) == 10
    assert cache.currsize == 20
    cache[10] = 10 * 2
    assert len(cache) == 10
    assert cache.currsize == 20
