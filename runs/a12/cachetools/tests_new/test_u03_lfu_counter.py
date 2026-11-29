from cachetools import *
from cachetools import LFUCache

def test_lfu_counter_on_setitem():
    """Test that __setitem__ increments the usage counter, not decrements."""
    cache = LFUCache(maxsize=3)
    cache[1] = 1
    assert cache[1] == 1
    cache[2] = 2
    cache[3] = 3
    cache[4] = 4
    remaining = list(cache.keys())
    print(f'Remaining keys: {remaining}')
    assert 1 in remaining, 'Item 1 should not be evicted (it was accessed twice)'
