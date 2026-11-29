from cachetools import *
import math
import random
from collections import OrderedDict
from cachetools import TLRUCache

class FakeTimer:
    """Fake timer for testing with predictable values."""

    def __init__(self, initial=0):
        self.time = initial

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

def prop_consistency_at_expiry_boundary(r):
    """Items at exact expiry time should be treated consistently across all methods."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 10
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    for i in range(5):
        cache[i] = i
    for key in range(5):
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        in_cache = key in cache
        try:
            _ = cache[key]
            accessible = True
        except KeyError:
            accessible = False
        try:
            cache[key]
        except KeyError:
            pass
        assert in_cache == accessible, f'Key {key}: in_cache={in_cache}, accessible={accessible}'

def prop_lru_eviction_order(r):
    """LRU eviction should remove least recently used item first."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 100
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    for i in range(3):
        cache[i] = i
    cache[1]
    cache[3] = 3
    assert 0 not in cache
    assert 1 in cache
    assert 2 in cache
    assert 3 in cache
    items = list(cache)
    assert items == [1, 2, 3] or items == [1, 3, 2]

def prop_expire_returns_expired_items(r):
    """expire() should return all expired items as (key, value) pairs."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 5
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    for i in range(5):
        cache[i] = i * 10
    for _ in range(10):
        timer.tick()
    expired = list(cache.expire())
    assert len(expired) == 5
    for key, value in expired:
        assert key in range(5)
        assert value == key * 10

def prop_expire_removes_expired_items(r):
    """After expire(), expired items should be removed from cache."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 5
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    for i in range(5):
        cache[i] = i * 10
    for _ in range(10):
        timer.tick()
    cache.expire()
    for i in range(5):
        assert i not in cache
        try:
            _ = cache[i]
            assert False, f'Key {i} should be expired'
        except KeyError:
            pass

def prop_setitem_skips_expired_items(r):
    """__setitem__ should skip items that are already expired."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 2
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    cache[1] = 100
    for _ in range(3):
        timer.tick()
    cache[2] = 200
    assert len(cache) == 1
    assert 1 in cache
    assert 2 not in cache

def prop_iter_excludes_expired_items(r):
    """__iter__ should not yield expired items."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 5
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    for i in range(5):
        cache[i] = i * 10
    for _ in range(10):
        timer.tick()
    items = list(cache)
    assert len(items) == 0

def prop_iter_includes_valid_items(r):
    """__iter__ should yield all non-expired items."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 100
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    keys = list(range(10))
    random.shuffle(keys)
    for k in keys:
        cache[k] = k * 10
    items = list(cache)
    assert set(items) == set(keys)

def prop_contains_and_getitem_agree(r):
    """k in cache and cache[k] should agree on item presence."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 100
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    for key in range(15):
        if key in range(10):
            cache[key] = key * 10
        in_cache = key in cache
        try:
            _ = cache[key]
            accessible = True
        except KeyError:
            accessible = False
        assert in_cache == accessible, f'Key {key}: in_cache={in_cache}, accessible={accessible}'

def prop_len_and_items_agree(r):
    """len(cache) should equal number of items in list(cache)."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 100
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    for i in range(15):
        cache[i] = i * 10
    assert len(cache) == len(list(cache))
    assert len(cache) == 10

def prop_popitem_returns_lru(r):
    """popitem() should return least recently used item."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 100
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    cache[0] = 0
    cache[1] = 1
    cache[2] = 2
    cache[1]
    key, value = cache.popitem()
    assert key == 0
    assert value == 0
    assert 1 in cache
    assert 2 in cache
    assert 0 not in cache

def prop_popitem_empty_raises(r):
    """popitem() on empty cache should raise KeyError."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 100
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    try:
        cache.popitem()
        assert False, 'Should have raised KeyError'
    except KeyError as e:
        assert 'TLRUCache' in str(e)

def prop_getitem_expired_raises(r):
    """__getitem__ on expired item should raise KeyError."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 5
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    cache[1] = 100
    for _ in range(6):
        timer.tick()
    try:
        _ = cache[1]
        assert False, 'Should have raised KeyError'
    except KeyError:
        pass

def prop_setitem_at_boundary_includes(r):
    """Item inserted at exact expiry time should be included."""
    timer = FakeTimer()
    ttu = lambda k, v, t: t + 10
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    cache[1] = 100
    for _ in range(10):
        timer.tick()
    assert 1 in cache
    assert cache[1] == 100

def test_prop_len_and_items_agree_seed0():
    prop_len_and_items_agree(random.Random(0))

def test_prop_len_and_items_agree_seed1():
    prop_len_and_items_agree(random.Random(1))
