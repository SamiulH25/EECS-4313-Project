from cachetools import MRUCache
from cachetools import *
from cachetools import LFUCache

def test_lfu_popitem_with_access():
    """Test popitem after accessing an item."""
    cache = LFUCache(maxsize=3)
    cache['a'] = 1
    cache['a']
    cache['b'] = 2
    key, value = cache.popitem()
    assert key == 'b'
