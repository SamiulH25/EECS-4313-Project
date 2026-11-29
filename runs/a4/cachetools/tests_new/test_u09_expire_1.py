from cachetools import *
from cachetools import TLRUCache
import random

class FakeTimer:

    def __init__(self, start):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

def test_expire_with_time_none():
    """Test expire with time=None (uses current timer)"""
    timer = FakeTimer(100)
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t, timer=timer)
    cache['a'] = 1
    expired = cache.expire()
    assert len(expired) == 1, f'Expected 1 expired item with time=None, got {len(expired)}'
if __name__ == '__main__':
    test_expire_boundary_equal()
    test_expire_boundary_below()
    test_expire_boundary_above()
    test_expire_with_time_none()
    test_expire_order_boundary()
    test_expire_multiple_items()
    test_expire_no_expired()
    test_expire_mixed_expired()
    print('All tests passed!')
