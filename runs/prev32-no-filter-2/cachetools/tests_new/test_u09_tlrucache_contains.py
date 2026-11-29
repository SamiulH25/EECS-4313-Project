from cachetools import *
from cachetools import TLRUCache
import time

def test_contains_at_exact_expiration():
    """At exact expiration time, __contains__ should behave consistently with __getitem__."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1)
    cache[1] = 'value'
    time.sleep(0)
    assert 1 in cache, 'Item should be in cache at t=0'
    time.sleep(1)
    assert 1 in cache, f'__contains__ should return True at exact expiration (t=1), but got {1 in cache}. This is inconsistent with __getitem__ which returns the value at exact expiration.'
