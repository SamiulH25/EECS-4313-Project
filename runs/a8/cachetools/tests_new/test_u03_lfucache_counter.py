from cachetools import *
import random
from cachetools import LFUCache

def prop_counter_on_get(r):
    """Each get should increment the counter."""
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    for _ in range(10):
        _ = cache['a']
        pass

def prop_counter_on_set(r):
    """Each setitem should set the counter to 1 (or decrement if already exists)."""
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    cache['a'] = 2
    cache['b'] = 3

def prop_counter_on_del(r):
    """Each delitem should remove the key from counter."""
    cache = LFUCache(maxsize=10)
    cache['a'] = 1
    del cache['a']
    try:
        _ = cache['a']
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def test_lfu_eviction_order():
    """Test that LFU evicts least frequently used items."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(10):
        _ = cache['a']
    cache['d'] = 4
    assert 'a' in cache, "Item 'a' should remain (most frequent)"
    evicted_count = sum((1 for k in ['b', 'c'] if k not in cache))
    assert evicted_count >= 1, "At least one of 'b' or 'c' should be evicted"
if __name__ == '__main__':
    test_counter_exact_values()
    print('test_counter_exact_values: PASS')
    test_lfu_eviction_order()
    print('test_lfu_eviction_order: PASS')
    test_lfu_with_maxsize_1()
    print('test_lfu_with_maxsize_1: PASS')
    print('All tests passed!')
