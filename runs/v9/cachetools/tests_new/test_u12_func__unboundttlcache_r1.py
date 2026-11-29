from cachetools import *
import math
import time
from cachetools.func import _UnboundTTLCache

def test_unbound_cache_with_zero_ttl():
    """Cache with zero TTL should immediately expire items."""
    fake_time = [0]

    class FakeTime:

        @staticmethod
        def monotonic():
            return fake_time[0]
    cache = _UnboundTTLCache(ttl=0, timer=FakeTime.monotonic)
    cache['item'] = 'value'
    fake_time[0] = 0
    try:
        cache['item']
        assert False, 'Item should have expired with zero TTL'
    except KeyError:
        pass
    assert 'item' not in cache
