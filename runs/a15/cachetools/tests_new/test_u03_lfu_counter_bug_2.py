from cachetools import *
from cachetools import LFUCache

def test_lfu_counter_after_many_operations():
    """Test counter behavior after many operations."""
    cache = LFUCache(maxsize=5)
    for i in range(1, 6):
        cache[i] = i
    for _ in range(3):
        _ = cache[1]
    cache[6] = 6
    assert 6 in cache
    assert 1 in cache

def test_lfu_popitem_with_setitem_bug():
    """Test popitem behavior when setitem has the decrement bug."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    for _ in range(5):
        _ = cache[1]
    key, value = cache.popitem()
    print(f'Popped item: {key} with value {value}')
    assert key != 1, 'popitem should not return the most frequently accessed item'
