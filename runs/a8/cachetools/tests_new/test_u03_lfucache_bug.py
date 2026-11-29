from cachetools import *
from cachetools import LFUCache

def test_lfu_eviction_after_access():
    """After accessing items, the most accessed should remain."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    for _ in range(5):
        _ = cache['a']
    _ = cache['b']
    cache['d'] = 4
    assert 'c' not in cache, "Item 'c' should be evicted (lowest counter)"
    assert 'a' in cache, "Item 'a' should remain (highest counter)"
    assert 'b' in cache, "Item 'b' should remain"
    assert 'd' in cache, "Item 'd' should be added"

def test_lfu_with_initial_counter():
    """Test that initial counter is 1, not -1."""
    cache = LFUCache(maxsize=2)
    cache['a'] = 1
    _ = cache['a']
    cache['b'] = 2
    cache['c'] = 3
    assert 'b' not in cache, "Item 'b' should be evicted (counter=1)"
    assert 'a' in cache, "Item 'a' should remain (counter=2)"
    assert 'c' in cache, "Item 'c' should be added (counter=1)"
if __name__ == '__main__':
    test_setitem_counter_should_not_be_negative()
    print('test_setitem_counter_should_not_be_negative: PASS')
    test_lfu_eviction_after_access()
    print('test_lfu_eviction_after_access: PASS')
    test_lfu_with_initial_counter()
    print('test_lfu_with_initial_counter: PASS')
    print('All tests passed!')
