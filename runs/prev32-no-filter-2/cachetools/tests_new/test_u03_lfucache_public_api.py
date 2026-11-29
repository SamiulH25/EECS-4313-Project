from cachetools import *
from cachetools import LFUCache

def test_lfu_get_increments_frequency():
    """Getting an item should increase its frequency."""
    cache = LFUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['a']
    result = cache.popitem()
    assert result == ('b', 2), f"Expected ('b', 2), got {result}"
if __name__ == '__main__':
    test_lfu_popitem_with_single_item()
    test_lfu_popitem_with_different_frequencies()
    test_lfu_get_increments_frequency()
    test_lfu_set_existing_key()
    test_lfu_popitem_with_three_items()
    print('All tests passed!')
