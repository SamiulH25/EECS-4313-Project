import random
from cachetools import *
import math
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from random import Random
from collections import OrderedDict
from cachetools import TLRUCache

class FakeTimer:
    """Fake timer that returns a fixed value."""

    def __init__(self, value):
        self.value = value

    def __call__(self):
        return self.value

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

def prop_contains_agrees_with_getitem_at_expiry_boundary(r):
    """When timer equals expires, __contains__ and __getitem__ should agree."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=FakeTimer(0))
    key = r.randint(0, 100)
    value = r.randint(0, 100)
    cache[key] = value
    cache.timer().value = 0
    cache.timer().value = 0
    try:
        _ = cache[key]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    contains_ok = key in cache
    assert contains_ok == getitem_ok, f'Mismatch at boundary: contains={contains_ok}, getitem_ok={getitem_ok}'

def prop_iter_excludes_expired_at_boundary(r):
    """When timer equals expires, __iter__ should not yield the key."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=FakeTimer(0))
    keys = [r.randint(0, 100) for _ in range(5)]
    for k in keys:
        cache[k] = r.randint(0, 100)
    yielded = list(cache)
    assert len(yielded) == 0, f'Expected 0 yielded items at boundary, got {len(yielded)}'

def prop_expire_removes_at_boundary(r):
    """expire() should remove items when timer equals expires."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=FakeTimer(0))
    key = r.randint(0, 100)
    value = r.randint(0, 100)
    cache[key] = value
    cache.timer().value = 0
    expired = list(cache.expire(0))
    assert (key, value) in expired, f'Expected ({key}, {value}) in expired, got {expired}'

def prop_setitem_skips_expired_at_boundary(r):
    """__setitem__ should skip insertion when time equals expires."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=FakeTimer(0))
    key = r.randint(0, 100)
    value = r.randint(0, 100)
    cache[key] = value
    assert key not in cache, f'Item should be skipped at boundary, but is in cache'

def prop_delitem_raises_at_boundary(r):
    """__delitem__ should raise KeyError when time equals expires."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=FakeTimer(0))
    key = r.randint(0, 100)
    value = r.randint(0, 100)
    cache[key] = value
    cache.timer().value = 0
    with pytest.raises(KeyError):
        del cache[key]

def prop_expire_cleanup_threshold(r):
    """Heap cleanup should trigger when order size exceeds items * 2."""
    cache = TLRUCache(maxsize=100, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for i in range(50):
        cache[i] = i
    for _ in range(60):
        cache.__order.append(type('Item', (), {'removed': True, 'expires': 0, 'key': 0})())
    cache.expire(0)
    assert len(cache.__order) <= len(cache.__items) * 2

def prop_contains_vs_getitem_consistency(r):
    """__contains__ and __getitem__ should be consistent for all items."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for _ in range(20):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
    for key in list(cache.keys()):
        try:
            _ = cache[key]
            getitem_ok = True
        except KeyError:
            getitem_ok = False
        contains_ok = key in cache
        assert contains_ok == getitem_ok, f'Inconsistency for key {key}: contains={contains_ok}, getitem_ok={getitem_ok}'

def prop_iter_vs_contains_consistency(r):
    """__iter__ should yield exactly the keys that __contains__ says exist."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for _ in range(20):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
    iter_keys = set(cache)
    contains_keys = set((k for k in cache if k in cache))
    assert iter_keys == contains_keys

def prop_getitem_vs_popitem_consistency(r):
    """popitem should return items that exist and are not expired."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for _ in range(20):
        key = r.randint(0, 100)
        value = r.randint(0, 100)
        cache[key] = value
    try:
        popped = cache.popitem()
        key, value = popped
        assert key in cache, f'popitem returned key {key} that is no longer in cache'
    except KeyError:
        pass

def prop_maxsize_boundary(r):
    """Cache should enforce maxsize correctly."""
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for i in range(10):
        cache[i] = i
    assert len(cache) == 5, f'Expected len 5, got {len(cache)}'
    for i in range(5, 10):
        assert i in cache, f'Key {i} should be in cache after eviction'

def prop_ttu_function_called_correctly(r):
    """ttu function should be called with correct arguments."""
    call_args = []

    def tracking_ttu(key, value, time):
        call_args.append((key, value, time))
        return time + 1000
    cache = TLRUCache(maxsize=10, ttu=tracking_ttu, timer=FakeTimer(0))
    cache['test_key'] = 'test_value'
    assert len(call_args) == 1
    assert call_args[0][0] == 'test_key'
    assert call_args[0][1] == 'test_value'
    assert call_args[0][2] == 0

def prop_timer_context_manager(r):
    """Timer context manager should work correctly."""
    call_times = []

    class TrackingTimer:

        def __init__(self):
            self.time = 0

        def __call__(self):
            return self.time

        def __enter__(self):
            t = self.time
            self.time += 1
            return t

        def __exit__(self, *args):
            pass
    timer = TrackingTimer()
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    assert timer.time == 2, f'Expected timer.time=2, got {timer.time}'

def prop_empty_cache_behavior(r):
    """Empty cache should behave correctly."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    assert len(cache) == 0
    assert 1 not in cache
    with pytest.raises(KeyError):
        _ = cache[1]
    with pytest.raises(KeyError):
        cache.popitem()
    assert list(cache) == []

def prop_get_default_vs_contains(r):
    """get(key, default) should agree with contains."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    cache['existing'] = 'value'
    sentinel = object()
    value = cache.get('existing', sentinel)
    assert value == 'value'
    assert 'existing' in cache
    value = cache.get('missing', sentinel)
    assert value is sentinel
    assert 'missing' not in cache

def prop_setitem_overwrites_existing(r):
    """__setitem__ should overwrite existing keys."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    cache['key'] = 'value1'
    cache['key'] = 'value2'
    assert cache['key'] == 'value2'
    assert len(cache) == 1

def prop_iter_order_preserved(r):
    """__iter__ should yield keys in some consistent order."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for i in range(20):
        cache[i] = i
    keys = list(cache)
    assert len(keys) > 0

def prop_multiple_expire_calls(r):
    """Multiple expire calls should be safe."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for i in range(20):
        cache[i] = i
    cache.expire(0)
    cache.expire(0)
    cache.expire(0)
    assert len(cache) > 0
    assert 0 in cache

def prop_pop_with_default(r):
    """pop with default should work correctly."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    cache['key'] = 'value'
    value = cache.pop('key', 'default')
    assert value == 'value'
    assert 'key' not in cache
    value = cache.pop('missing', 'default')
    assert value == 'default'

def prop_setdefault_behavior(r):
    """setdefault should work correctly."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    cache['existing'] = 'value'
    value = cache.setdefault('missing', 'default')
    assert value == 'default'
    assert cache['missing'] == 'default'
    value = cache.setdefault('existing', 'other')
    assert value == 'value'
    assert cache['existing'] == 'value'

def prop_clear_resets_cache(r):
    """clear() should reset the cache."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1000, timer=FakeTimer(0))
    for i in range(20):
        cache[i] = i
    cache.clear()
    assert len(cache) == 0
    assert 0 not in cache
    assert list(cache) == []

def prop_getitem_vs_iter_consistency_at_boundary(r):
    """__getitem__ and __iter__ should agree on what's accessible at boundary."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=FakeTimer(0))
    for i in range(20):
        cache[i] = i
    for key in list(cache.keys()):
        try:
            _ = cache[key]
            getitem_ok = True
        except KeyError:
            getitem_ok = False
    iter_keys = list(cache)
    assert all((not getitem_ok for _ in range(20)))
    assert len(iter_keys) == 0

def test_prop_iter_vs_contains_consistency_seed0():
    prop_iter_vs_contains_consistency(random.Random(0))

def test_prop_iter_vs_contains_consistency_seed1():
    prop_iter_vs_contains_consistency(random.Random(1))
