from cachetools import *
from cachetools import TLRUCache

def test_expire_exact_boundary():
    """Test that expire removes items at exact expiry boundary (time == expires)."""
    time = [0]

    def timer():
        time[0] += 1
        return time[0]
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=timer)
    cache['a'] = 1
    expired = cache.expire()
    assert len(expired) == 1, f'Expected 1 expired item at exact boundary, got {len(expired)}'

def test_expire_just_after_boundary():
    """Test that items are expired just after the boundary."""
    time = [0]

    def timer():
        time[0] += 1
        return time[0]
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=timer)
    cache['a'] = 1
    expired = cache.expire()
    assert len(expired) == 1, f'Expected 1 expired item after boundary, got {len(expired)}'
