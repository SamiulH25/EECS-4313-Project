from cachetools import *
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

def test_expire_with_timer_change():
    """
    When time=None, the current timer value should be used.
    """
    timer = FakeTimer(100)
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t, timer=timer)
    cache['a'] = 1
    timer.tick()
    timer.tick()
    timer.tick()
    expired = cache.expire()
    assert len(expired) == 1, f'Expected 1 expired item, got {len(expired)}'
if __name__ == '__main__':
    test_expire_time_none_uses_timer()
    test_expire_explicit_time()
    test_expire_explicit_time_future()
    test_expire_explicit_time_past()
    test_expire_with_timer_change()
    print('All tests passed!')
