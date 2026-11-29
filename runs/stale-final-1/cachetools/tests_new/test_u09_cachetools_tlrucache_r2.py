"""Tests for TLRUCache eviction order and expiration boundary bugs."""
from cachetools import *
import collections
import heapq
import random
from hypothesis import given, strategies as st
import pytest
from cachetools import TLRUCache

class FakeTimer:
    """A fake timer that returns a fixed value."""

    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

    def __call__(self):
        return self.value

def ref_lru_cache(maxsize, ttu_func, timer_func, getsizeof_func=None):
    """Reference LRU cache implementation using OrderedDict."""
    cache = collections.OrderedDict()
    timer = timer_func()

    def get(key):
        if key not in cache:
            raise KeyError(key)
        item = cache[key]
        if timer_func() > item['expires']:
            raise KeyError(key)
        cache.move_to_end(key)
        return item['value']

    def set(key, value):
        nonlocal timer
        now = timer_func()
        expires = ttu_func(key, value, now)
        if now > expires:
            return
        if key in cache:
            del cache[key]
        cache[key] = {'value': value, 'expires': expires}

    def contains(key):
        if key not in cache:
            return False
        item = cache[key]
        return timer_func() <= item['expires']

    def items():
        result = []
        for key in cache:
            if timer_func() <= cache[key]['expires']:
                result.append((key, cache[key]['value']))
        return result

    def popitem():
        if not cache:
            raise KeyError('Cache is empty')
        key, item = next(iter(cache.items()))
        if timer_func() > item['expires']:
            raise KeyError('Item expired')
        del cache[key]
        return (key, item['value'])

    def expire(time=None):
        expired = []
        if time is None:
            time = timer_func()
        keys_to_remove = []
        for key, item in cache.items():
            if time > item['expires']:
                keys_to_remove.append(key)
        for key in keys_to_remove:
            expired.append((key, cache.pop(key)['value']))
        return expired

def random_ttu_func(r, max_value=100):
    """Random ttu function that returns a fixed time-to-use."""

    def ttu(key, value, now):
        return now + r.random() * max_value
    return ttu

@given(st.integers(min_value=1, max_value=100), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20))
def prop_lru_eviction_order_after_expiry_boundary(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: After items expire exactly at their expiration time,
    they should still be considered valid (<= not <).
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    for i, key in enumerate(keys):
        cache[key] = f'value_{i}'
    for key in keys:
        assert key in cache, f'Key {key} should be in cache at boundary'
        assert cache[key] == f'value_{i}', f'Key {key} should have correct value'
    timer.value = base_time + ttu_offset + 0.5
    for key in keys:
        assert key not in cache, f'Key {key} should be expired'
        with pytest.raises(KeyError):
            cache[key]

@given(st.integers(min_value=1, max_value=50), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=15))
def prop_setitem_at_exact_expiration_includes(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: Items set when timer == expires should be included in cache.
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    key = keys[0]
    cache[key] = 'test_value'
    assert key in cache, 'Item should be in cache at exact expiration boundary'
    assert cache[key] == 'test_value'
    timer.value = base_time + ttu_offset + 0.1
    assert key not in cache, 'Item should be expired after boundary'

@given(st.integers(min_value=1, max_value=50), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=15))
def prop_contains_and_getitem_agree_at_boundary(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: __contains__ and __getitem__ should agree at expiration boundary.
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    key = keys[0]
    cache[key] = 'test_value'
    contains_result = key in cache
    try:
        cache[key]
        getitem_result = True
    except KeyError:
        getitem_result = False
    assert contains_result == getitem_result, f'__contains__ and __getitem__ disagree at boundary: contains={contains_result}, getitem={getitem_result}'
    timer.value = base_time + ttu_offset + 0.1
    contains_result = key in cache
    try:
        cache[key]
        getitem_result = True
    except KeyError:
        getitem_result = False
    assert contains_result == getitem_result, f'__contains__ and __getitem__ disagree after boundary: contains={contains_result}, getitem={getitem_result}'

@given(st.integers(min_value=1, max_value=50), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=15))
def prop_expire_at_exact_boundary_removes(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: expire() should remove items that have exceeded their time-to-use.
    Items at exact expiration (timer == expires) should NOT be removed.
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    for i, key in enumerate(keys):
        cache[key] = f'value_{i}'
    timer.value = base_time + ttu_offset
    expired = cache.expire()
    assert len(expired) == 0, f'No items should be expired at exact boundary, got {len(expired)}'
    for key in keys:
        assert key in cache, f'Key {key} should still be in cache at exact boundary'

@given(st.integers(min_value=1, max_value=50), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=15))
def prop_iter_at_exact_boundary_includes_all(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: __iter__ should include items at exact expiration boundary.
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    for i, key in enumerate(keys):
        cache[key] = f'value_{i}'
    timer.value = base_time + ttu_offset
    items = list(cache)
    assert set(items) == set(keys), f'All keys should be in iteration at exact boundary, got {items}'

@given(st.integers(min_value=1, max_value=50), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=15))
def prop_delitem_at_exact_boundary_succeeds(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: __delitem__ should succeed at exact expiration boundary.
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    key = keys[0]
    cache[key] = 'test_value'
    timer.value = base_time + ttu_offset
    assert key in cache, 'Item should be in cache at exact boundary'
    del cache[key]
    assert key not in cache, 'Item should be deleted'

@given(st.integers(min_value=1, max_value=50), st.integers(min_value=0, max_value=1000), st.integers(min_value=1, max_value=100), st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=15))
def prop_setitem_with_exactly_equal_time_expires(r, maxsize, base_time, ttu_offset, keys):
    """
    Property: __setitem__ should skip items that are already expired (time > expires).
    """
    timer = FakeTimer(base_time)
    ttu_func = lambda key, value, now: now + ttu_offset
    cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=lambda: timer.value)
    key = keys[0]
    cache[key] = 'first_value'
    timer.value = base_time + ttu_offset + 0.1
    cache[keys[1]] = 'second_value'
    assert keys[1] not in cache, 'Item set when already expired should be skipped'

def test_expire_returns_expired_items():
    """Test that expire() returns expired items."""
    timer = FakeTimer(100)
    ttu_func = lambda k, v, now: now + 50
    cache = TLRUCache(maxsize=10, ttu=ttu_func, timer=lambda: timer.value)
    cache['x'] = 1
    cache['y'] = 2
    assert 'x' in cache
    assert 'y' in cache
    timer.value = 200
    expired = cache.expire()
    assert len(expired) == 2, f'Expected 2 expired items, got {len(expired)}'
    assert 'x' not in cache
    assert 'y' not in cache
