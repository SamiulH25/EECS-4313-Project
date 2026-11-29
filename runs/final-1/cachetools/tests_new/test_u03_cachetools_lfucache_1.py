from cachetools import *
from cachetools import LFUCache

def test_lfu_counter_increments_on_get():
    """Test that LFU counter increments correctly on get operations."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']
    _ = cache['a']
    _ = cache['b']
    key, value = cache.popitem()
    assert key == 'c', f"Expected 'c' (least used), got {key}"
    key, value = cache.popitem()
    assert key == 'b', f"Expected 'b' (1 access), got {key}"
    key, value = cache.popitem()
    assert key == 'a', f"Expected 'a' (2 accesses), got {key}"

def test_lfu_evicts_least_frequently_used():
    """Test that LFU evicts items with lowest frequency."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    for _ in range(10):
        _ = cache['a']
    key, value = cache.popitem()
    assert key == 'b', f"Expected 'b' (count 1), got {key}"
    assert value == 2, f'Expected value 2, got {value}'

def test_lfu_multiple_items_same_frequency():
    """Test eviction when multiple items have same frequency."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    _ = cache['a']
    cache.popitem()
    assert 'b' not in cache, f"Expected 'b' to be evicted"
    assert 'a' in cache, f"Expected 'a' to remain"
if __name__ == '__main__':
    test_lfu_counter_increments_on_get()
    test_lfu_counter_initial_count_is_one()
    test_lfu_evicts_least_frequently_used()
    test_lfu_popitem_raises_keyerror_on_empty()
    test_lfu_getsizeof_custom()
    test_lfu_counter_decrements_on_setitem()
    test_lfu_multiple_items_same_frequency()
    test_lfu_insertion_with_existing_key()
    test_lfu_full_cache_eviction()
    print('All tests passed!')
