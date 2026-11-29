"""Test TLRUCache TTL boundary consistency."""
from cachetools import *
import time
from cachetools import TLRUCache

def test_contains_vs_getitem_boundary():
    """Test that __contains__ and __getitem__ use consistent boundary."""
    timer = [0]

    def my_timer():
        return timer[0]

    def ttu(key, value, now):
        return now + 10
    cache = TLRUCache(maxsize=2, ttu=ttu, timer=my_timer)
    cache['a'] = 1
    assert 'a' in cache, 'Item should be present'
    timer[0] = 10
    assert 'a' not in cache, 'Item should be expired at exact time with < comparison'
    try:
        cache['a']
        assert False, '__getitem__ should raise KeyError at exact expiration'
    except KeyError:
        pass
    timer[0] = 11
    assert 'a' not in cache, 'Item should be expired'
    try:
        cache['a']
        assert False, '__getitem__ should raise KeyError'
    except KeyError:
        pass

def test_cache_getitem_at_exact_expiration():
    """Verify that __getitem__ uses <= (so item is expired at exact time)."""
    timer = [0]

    def my_timer():
        return timer[0]

    def ttu(key, value, now):
        return now + 5
    cache = TLRUCache(maxsize=2, ttu=ttu, timer=my_timer)
    cache['x'] = 1
    timer[0] = 5
    try:
        cache['x']
        assert False, '__getitem__ should raise KeyError at exact expiration'
    except KeyError:
        pass
if __name__ == '__main__':
    test_contains_vs_getitem_boundary()
    test_expire_at_exact_boundary()
    test_expire_with_time_parameter()
    test_cache_contains_at_exact_expiration()
    test_cache_getitem_at_exact_expiration()
    print('All tests passed!')
