from cachetools import *
from cachetools import LFUCache

def test_lfu_popitem_returns_least_frequent():
    """Test that popitem returns least frequently used item."""
    cache = LFUCache(maxsize=3, getsizeof=lambda x: 1)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    _ = cache[2]
    _ = cache[2]
    _ = cache[2]
    key, value = cache.popitem()
    assert key == 1
    assert value == 1

def test_lfu_access_pattern():
    """Test LFUCache access pattern with multiple items."""
    cache = LFUCache(maxsize=3, getsizeof=lambda x: 1)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    for _ in range(3):
        _ = cache[1]
    _ = cache[2]
    cache[4] = 4
    assert 3 not in cache
    assert 1 in cache
    assert 2 in cache
    assert 4 in cache
if __name__ == '__main__':
    test_lfu_counter_increments_on_get()
    test_lfu_counter_decrements_on_setitem()
    test_lfu_popitem_returns_least_frequent()
    test_lfu_empty_popitem()
    test_lfu_access_pattern()
    test_lfu_len_and_currsize()
    print('All tests passed!')
