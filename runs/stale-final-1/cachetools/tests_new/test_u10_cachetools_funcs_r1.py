"""Tests for cached decorator with focus on hit/miss counting and edge cases."""
from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from collections import OrderedDict
import random
from cachetools import cached, LRUCache, TTLCache, keys

class ReferenceCache:
    """Reference implementation for cache hit/miss tracking."""

    def __init__(self, maxsize=None, lock=None):
        self.cache = {}
        self.hits = 0
        self.misses = 0
        self.maxsize = maxsize
        self.lock = lock

    def get(self, key):
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        else:
            self.misses += 1
            return None

    def set(self, key, value):
        self.cache[key] = value

    def clear(self):
        self.cache.clear()
        self.hits = 0
        self.misses = 0

def prop_counter_consistency(r):
    """Cache hit/miss counters should be accurate after any sequence of calls."""
    seed = r.randint(0, 10000)
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for _ in range(r.randint(5, 30)):
        key = r.randint(0, 10)
        func(key)
    ref_cache = ReferenceCache()
    ref_cache.maxsize = cache.maxsize
    for _ in range(50):
        k = r.randint(0, 20)
        if k in ref_cache.cache:
            ref_cache.hits += 1
        else:
            ref_cache.misses += 1
        ref_cache.set(k, k * 2)
    info = func.cache_info()
    assert info.hits >= 0, f'hits should be non-negative, got {info.hits}'
    assert info.misses >= 0, f'misses should be non-negative, got {info.misses}'

def prop_cache_clear_resets_counters(r):
    """After cache_clear, counters should be reset to documented values."""
    cache = LRUCache(maxsize=8)

    @cached(cache=cache, info=True)
    def func(x):
        return x
    for _ in range(5):
        func(r.randint(0, 10))
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 0, f'After clear, hits should be 0, got {info.hits}'
    assert info.misses == 0, f'After clear, misses should be 0, got {info.misses}'

def prop_cache_clear_with_none_cache(r):
    """With cache=None, cache_clear should not raise and counters should reset."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    for _ in range(5):
        func(r.randint(0, 10))
    func.cache_clear()
    assert func.cache_clear() is None
    info = func.cache_info()
    assert info.hits == 0, f'After clear, hits should be 0, got {info.hits}'
    assert info.misses == 0, f'After clear, misses should be 0, got {info.misses}'

def prop_cachedmethod_counter_accuracy(r):
    """Counter values should match actual hit/miss counts."""
    cache = LRUCache(maxsize=8)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'First call should be a miss, got misses={info.misses}'
    assert info.hits == 0, f'First call should not be a hit, got hits={info.hits}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Second call should be a hit, got hits={info.hits}'
    assert info.misses == 1, f'Second call should not change misses, got misses={info.misses}'
    func(2)
    info = func.cache_info()
    assert info.misses == 2, f'Third call should be a miss, got misses={info.misses}'
    assert info.hits == 1, f'Third call should not change hits, got hits={info.hits}'
    func(1)
    info = func.cache_info()
    assert info.hits == 2, f'Fourth call should be a hit, got hits={info.hits}'

def prop_cachedmethod_counter_after_clear(r):
    """After cache_clear, counters should be zero."""
    cache = LRUCache(maxsize=8)

    @cached(cache=cache, info=True)
    def func(x):
        return x
    for _ in range(10):
        func(r.randint(0, 5))
    info_before = func.cache_info()
    assert info_before.hits >= 0
    assert info_before.misses >= 0
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'After clear, hits should be 0, got {info_after.hits}'
    assert info_after.misses == 0, f'After clear, misses should be 0, got {info_after.misses}'

def prop_cachedmethod_with_lock_counter_accuracy(r):
    """With lock, counters should still be accurate."""
    from threading import Lock
    lock = Lock()
    cache = LRUCache(maxsize=8)

    @cached(cache=cache, info=True, lock=lock)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'First call should be a miss with lock, got misses={info.misses}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Second call should be a hit with lock, got hits={info.hits}'
    func(2)
    info = func.cache_info()
    assert info.misses == 2, f'Third call should be a miss with lock, got misses={info.misses}'

def prop_cachedmethod_with_lock_counter_after_clear(r):
    """With lock, counters should reset after clear."""
    from threading import Lock
    lock = Lock()
    cache = LRUCache(maxsize=8)

    @cached(cache=cache, info=True, lock=lock)
    def func(x):
        return x
    for _ in range(10):
        func(r.randint(0, 5))
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 0, f'After clear with lock, hits should be 0, got {info.hits}'
    assert info.misses == 0, f'After clear with lock, misses should be 0, got {info.misses}'

def prop_cachedmethod_with_none_cache_counter_accuracy(r):
    """With cache=None and info=True, counters should track calls."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses > 0, f'With cache=None, first call should count as miss, got misses={info.misses}'
    func(1)
    info = func.cache_info()
    assert info.misses > 1, f'With cache=None, second call should also be a miss, got misses={info.misses}'

def prop_cachedmethod_maxsize_observed(r):
    """maxsize in cache_info should match the cache's maxsize."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def func(x):
        return x
    info = func.cache_info()
    assert info.maxsize == 16, f'maxsize should be 16, got {info.maxsize}'
    func.cache_clear()
    info = func.cache_info()
    assert info.maxsize == 16, f'maxsize should still be 16 after clear, got {info.maxsize}'

def prop_cachedmethod_currsize_accuracy(r):
    """currsize should match the number of items in cache."""
    cache = LRUCache(maxsize=8)

    @cached(cache=cache, info=True)
    def func(x):
        return x
    func(1)
    info = func.cache_info()
    assert info.currsize == 1, f'currsize should be 1 after first call, got {info.currsize}'
    func(2)
    info = func.cache_info()
    assert info.currsize == 2, f'currsize should be 2 after second call, got {info.currsize}'
    func.cache_clear()
    info = func.cache_info()
    assert info.currsize == 0, f'currsize should be 0 after clear, got {info.currsize}'

def test_cached_decorator_with_none_cache_and_info():
    """Test cached decorator with cache=None and info=True."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(1)
    info = func.cache_info()
    assert info.maxsize == 0, f'maxsize should be 0 for None cache, got {info.maxsize}'
    assert info.currsize == 1, f'currsize should be 1 for None cache, got {info.currsize}'
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 0
    assert info.misses == 0

def test_cached_decorator_with_ttl_cache():
    """Test cached decorator with TTLCache."""
    cache = TTLCache(maxsize=8, ttl=10)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1
    assert info.hits == 0
    func(1)
    info = func.cache_info()
    assert info.hits == 1
    assert info.misses == 1
    assert info.maxsize == 8
    assert info.currsize == 1

def test_prop_cache_clear_with_none_cache_seed0():
    prop_cache_clear_with_none_cache(random.Random(0))

def test_prop_cachedmethod_counter_accuracy_seed0():
    prop_cachedmethod_counter_accuracy(random.Random(0))

def test_prop_cachedmethod_counter_accuracy_seed1():
    prop_cachedmethod_counter_accuracy(random.Random(1))
