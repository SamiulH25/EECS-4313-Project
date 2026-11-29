from cachetools import *
import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start_time=0):
        self._time = start_time

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

    def set_time(self, t):
        self._time = t

def default_ttu(_key, _value, _time):
    """Returns infinity - items never expire."""
    return float('inf')

def finite_ttu(_key, _value, _time):
    """Returns time + 1 - items expire after 1 tick."""
    return _time + 1

def instant_ttu(_key, _value, _time):
    """Returns same time - items are instantly expired."""
    return _time

def test_expire_without_time_uses_current_timer():
    """Test that expire(None) uses current timer value."""
    timer = FakeTimer(start_time=10)
    cache = TLRUCache(maxsize=10, ttu=finite_ttu, timer=timer)
    cache[1] = 'one'
    assert len(cache) == 1
    timer.set_time(10)
    expired = list(cache.expire(None))
    assert len(expired) == 0
    assert len(cache) == 1
    timer.set_time(12)
    expired = list(cache.expire(None))
    assert len(expired) == 1
    assert expired[0][0] == 1
    assert len(cache) == 0

def test_setitem_expiration_boundary_exact_time_not_skipped():
    """Item with ttl exactly equal to current time should be inserted."""
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=10, ttu=instant_ttu, timer=timer)
    cache[1] = 'one'
    assert 1 in cache

def test_contains_and_getitem_consistency_at_expiry_boundary():
    """k in c and c[k] should agree at exact expiry boundary."""
    timer = FakeTimer(start_time=10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=timer)
    cache[1] = 'one'
    assert 1 in cache
    assert cache[1] == 'one'
    timer.set_time(11)
    assert 1 not in cache
    with pytest.raises(KeyError):
        cache[1]
