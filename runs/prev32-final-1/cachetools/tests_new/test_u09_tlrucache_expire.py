from cachetools import *
from cachetools import TLRUCache
import time

def test_expire_with_explicit_time():
    """Test that expire with explicit time parameter works."""
    timer = [0]

    def my_timer():
        return timer[0]
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=my_timer)
    cache['key1'] = 'value1'
    timer[0] = 0
    expired = list(cache.expire(2))
    assert len(expired) == 1
    assert 'key1' not in cache

def test_expire_multiple_items():
    """Test expire with multiple items."""
    timer = [0]

    def my_timer():
        return timer[0]
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=my_timer)
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    cache['key3'] = 'value3'
    timer[0] = 2
    expired = list(cache.expire())
    assert len(expired) == 3
    assert set(expired) == {('key1', 'value1'), ('key2', 'value2'), ('key3', 'value3')}
