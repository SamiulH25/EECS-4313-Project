from cachetools import *
import random
from cachetools import TLRUCache

def test_tlrucache_expire_many_removed_items():
    """Test expire with many removed items in the heap."""
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 100, timer=lambda: 0)
    for i in range(10):
        cache[i] = i
    expired = cache.expire()
    print(f'Expired items: {expired}')
    print(f'Remaining cache size: {len(cache)}')
if __name__ == '__main__':
    test_tlrucache_expire_threshold_boundary()
    test_tlrucache_expire_many_removed_items()
