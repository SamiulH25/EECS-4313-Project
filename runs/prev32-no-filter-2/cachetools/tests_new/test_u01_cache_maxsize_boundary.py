from cachetools import *
from cachetools import Cache, LRUCache

def test_cache_setitem_with_larger_items():
    """Test that items with larger sizes are handled correctly."""
    cache = Cache(maxsize=10, getsizeof=lambda x: x)
    cache[1] = 1
    cache[2] = 2
    cache[3] = 3
    cache[4] = 4
    assert len(cache) == 4, f'Expected 4 items, got {len(cache)}'
    cache[5] = 5
    assert len(cache) == 4, f'Expected 4 items after adding size-5 item, got {len(cache)}'
