from cachetools import *
import random
from cachetools import TLRUCache

def prop_contains_vs_getitem_consistency(r):
    """__contains__ and __getitem__ should have consistent expiry boundary behavior."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 100, timer=lambda: 0)
    cache[1] = 1
    cache[2] = 2
    assert 1 in cache
    assert cache[1] == 1

    def timer_100():
        return 100
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 100, timer=timer_100)
    cache[1] = 1
    cache[2] = 2
    contains_result = 1 in cache
    try:
        getitem_result = cache[1]
        getitem_success = True
    except KeyError:
        getitem_success = False
    assert contains_result == getitem_success, f'contains={contains_result}, getitem_success={getitem_success}'

def prop_setitem_expiry_boundary(r):
    """__setitem__ should accept items that expire exactly at current time."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=lambda: 0)
    result = cache[1] = 1
    assert 1 in cache, 'Item with ttu=0 should be accepted when time=0 (using <=)'

def prop_delitem_expiry_boundary(r):
    """__delitem__ should allow deletion of items expiring exactly at current time."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=lambda: 0)
    cache[1] = 1
    try:
        del cache[1]
        delete_success = True
    except KeyError:
        delete_success = False
    assert delete_success, 'Item with ttu=0 should be deletable when time=0 (using <=)'

def prop_iter_expiry_boundary(r):
    """__iter__ should include items expiring exactly at current time."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=lambda: 0)
    cache[1] = 1
    cache[2] = 2
    items = list(cache)
    assert 1 in items, 'Item with ttu=0 should be iterable when time=0 (using <)'
    assert 2 in items, 'Item with ttu=0 should be iterable when time=0 (using <)'

def prop_expire_boundary(r):
    """expire() should include items expiring exactly at current time."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=lambda: 0)
    cache[1] = 1
    cache[2] = 2
    expired = list(cache.expire(0))
    assert len(expired) == 2, f'Both items should be expired at time=0, got {len(expired)}'

def test_u09_setitem_exact_expiry():
    """Test that __setitem__ accepts items with ttu exactly equal to current time."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=lambda: 0)
    cache[1] = 1
    assert 1 in cache, '__setitem__ should accept item with ttu == current time'

def test_u09_iter_exact_expiry():
    """Test that __iter__ includes items expiring exactly at current time."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=lambda: 0)
    cache[1] = 1
    cache[2] = 2
    items = list(cache)
    assert 1 in items, '__iter__ should include item with expires == current time'
    assert 2 in items, '__iter__ should include item with expires == current time'

def test_prop_setitem_expiry_boundary_seed0():
    prop_setitem_expiry_boundary(random.Random(0))

def test_prop_setitem_expiry_boundary_seed1():
    prop_setitem_expiry_boundary(random.Random(1))

def test_prop_iter_expiry_boundary_seed0():
    prop_iter_expiry_boundary(random.Random(0))

def test_prop_iter_expiry_boundary_seed1():
    prop_iter_expiry_boundary(random.Random(1))

def test_prop_expire_boundary_seed0():
    prop_expire_boundary(random.Random(0))

def test_prop_expire_boundary_seed1():
    prop_expire_boundary(random.Random(1))
