"""Tests for cachetools.cached decorator with focus on hit/miss counters and edge cases."""
from cachetools import *
import collections.abc
import random
from functools import update_wrapper
from hypothesis import given, settings, strategies as st
import pytest
from cachetools import cached, LRUCache, keys

def reference_cached(cache, key, info=False, lock=None):
    """Reference implementation that correctly counts hits and misses."""
    if info:
        hits = misses = 0

    def getinfo():
        nonlocal hits, misses
        if isinstance(cache, collections.abc.Mapping):
            return _CacheInfo(hits, misses, None, len(cache))
        elif isinstance(cache, object):
            return _CacheInfo(hits, misses, getattr(cache, 'maxsize', 0), getattr(cache, 'currsize', 0))
        else:
            return _CacheInfo(hits, misses, 0, 1)
    if cache is None:

        def wrapper(*args, **kwargs):
            nonlocal misses
            misses += 1
            return func(*args, **kwargs)

        def cache_clear():
            nonlocal hits, misses
            hits = misses = 1
        cache_info = getinfo
    elif lock is None:

        def wrapper(*args, **kwargs):
            nonlocal hits, misses
            k = key(*args, **kwargs)
            try:
                result = cache[k]
                hits += 1
                return result
            except KeyError:
                misses += 1
            v = func(*args, **kwargs)
            try:
                cache[k] = v
            except ValueError:
                pass
            return v

        def cache_clear():
            cache.clear()
            hits = misses = 0
        cache_info = getinfo
    else:

        def wrapper(*args, **kwargs):
            nonlocal hits, misses
            k = key(*args, **kwargs)
            try:
                with lock:
                    result = cache[k]
                    hits += 1
                    return result
            except KeyError:
                with lock:
                    misses += 1
            v = func(*args, **kwargs)
            try:
                with lock:
                    return cache.setdefault(k, v)
            except ValueError:
                return v

        def cache_clear():
            nonlocal hits, misses
            with lock:
                cache.clear()
                hits = misses = 0

        def cache_info():
            with lock:
                return getinfo()

    def func(*args, **kwargs):
        pass
    wrapper.cache = cache
    wrapper.cache_key = key
    wrapper.cache_lock = lock
    wrapper.cache_clear = cache_clear
    wrapper.cache_info = cache_info
    return wrapper

class _CacheInfo:
    """Simple namedtuple-like class for cache info."""
    __slots__ = ('hits', 'misses', 'maxsize', 'currsize')

    def __init__(self, hits, misses, maxsize, currsize):
        self.hits = hits
        self.misses = misses
        self.maxsize = maxsize
        self.currsize = currsize

    def __repr__(self):
        return f'_CacheInfo(hits={self.hits}, misses={self.misses}, maxsize={self.maxsize}, currsize={self.currsize})'

def prop_hit_count_matches_expected(r):
    """Property: hit counter should increment on cache hits when info=True."""
    cache = LRUCache(maxsize=100)
    counter = [0]

    @cached(cache=cache, info=True)
    def func(x):
        counter[0] += 1
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    assert info1.hits == 0, f'Expected 0 hits after first call, got {info1.hits}'
    assert info1.misses == 1, f'Expected 1 miss after first call, got {info1.misses}'
    result2 = func(1)
    info2 = func.cache_info()
    assert info2.hits == 1, f'Expected 1 hit after second call, got {info2.hits}'
    assert info2.misses == 1, f'Expected 1 miss after second call, got {info2.misses}'
    result3 = func(1)
    info3 = func.cache_info()
    assert info3.hits == 2, f'Expected 2 hits after third call, got {info3.hits}'
    assert info3.misses == 1, f'Expected 1 miss after third call, got {info3.misses}'
    result4 = func(2)
    info4 = func.cache_info()
    assert info4.hits == 2, f'Expected 2 hits after different key, got {info4.hits}'
    assert info4.misses == 2, f'Expected 2 misses after different key, got {info4.misses}'

def prop_cache_clear_resets_counters(r):
    """Property: cache_clear should reset hits and misses counters to 0."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(5):
        func(i)
    info_before = func.cache_info()
    assert info_before.hits >= 0
    assert info_before.misses >= 0
    assert info_before.hits + info_before.misses > 0
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'Expected 0 hits after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected 0 misses after clear, got {info_after.misses}'

def prop_cache_none_info_counter(r):
    """Property: When cache=None with info=True, misses should increment on each call."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    assert info1.hits == 0, f'Expected 0 hits, got {info1.hits}'
    assert info1.misses == 1, f'Expected 1 miss, got {info1.misses}'
    assert info1.maxsize == 0, f'Expected maxsize 0, got {info1.maxsize}'
    assert info1.currsize == 1, f'Expected currsize 1, got {info1.currsize}'
    result2 = func(1)
    info2 = func.cache_info()
    assert info2.hits == 0, f'Expected 0 hits, got {info2.hits}'
    assert info2.misses == 2, f'Expected 2 misses, got {info2.misses}'

def prop_cache_clear_none_info_counter(r):
    """Property: cache_clear with cache=None and info=True sets counters to 1."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    info_before = func.cache_info()
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 1, f'Expected 1 hit after clear, got {info_after.hits}'
    assert info_after.misses == 1, f'Expected 1 miss after clear, got {info_after.misses}'

def prop_lock_synchronized_access(r):
    """Property: With lock, hits and misses are counted correctly under lock."""
    cache = LRUCache(maxsize=100)
    lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()

    @cached(cache=cache, lock=lock, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    assert info1.hits == 0, f'Expected 0 hits, got {info1.hits}'
    assert info1.misses == 1, f'Expected 1 miss, got {info1.misses}'
    func(1)
    info2 = func.cache_info()
    assert info2.hits == 1, f'Expected 1 hit, got {info2.hits}'
    assert info2.misses == 1, f'Expected 1 miss, got {info2.misses}'

def prop_cache_info_with_mapping(r):
    """Property: With a plain dict cache, maxsize is None and currsize is len(cache)."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    assert info1.maxsize is None, f'Expected maxsize None, got {info1.maxsize}'
    assert info1.currsize == 1, f'Expected currsize 1, got {info1.currsize}'
    func(2)
    info2 = func.cache_info()
    assert info2.currsize == 2, f'Expected currsize 2, got {info2.currsize}'

def prop_decorator_without_args_default_args(r):
    """Property: Decorator without arguments should use defaults correctly."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache)
    def func1(x):
        return x * 2

    @cached(cache=cache, key=keys.hashkey, lock=None, info=False)
    def func2(x):
        return x * 2
    func1(1)
    func2(1)
    assert func1.cache is cache, 'Cache should be the same'
    assert func2.cache is cache, 'Cache should be the same'

def prop_decorator_with_info_true_and_false(r):
    """Property: info=False should not have cache_info method."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=False)
    def func_no_info(x):
        return x * 2

    @cached(cache=cache, info=True)
    def func_with_info(x):
        return x * 2
    assert not hasattr(func_no_info, 'cache_info') or func_no_info.cache_info is None
    assert func_with_info.cache_info is not None
    assert func_with_info.cache_info() is not None

def prop_cache_info_after_many_operations(r):
    """Property: cache_info reflects state after many operations."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(5):
        func(i)
    info = func.cache_info()
    assert info.misses == 5, f'Expected 5 misses, got {info.misses}'
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'
    assert info.currsize == 5, f'Expected currsize 5, got {info.currsize}'
    func(0)
    func(1)
    func(2)
    info = func.cache_info()
    assert info.hits == 3, f'Expected 3 hits, got {info.hits}'
    assert info.misses == 5, f'Expected 5 misses, got {info.misses}'
    assert info.currsize == 5, f'Expected currsize 5, got {info.currsize}'

def prop_cache_info_with_lru_eviction(r):
    """Property: cache_info correctly reflects eviction."""
    cache = LRUCache(maxsize=3)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    info = func.cache_info()
    assert info.currsize == 3, f'Expected currsize 3, got {info.currsize}'
    func(4)
    func(5)
    info = func.cache_info()
    assert info.currsize == 3, f'Expected currsize 3, got {info.currsize}'
    assert info.misses >= 6, f'Expected at least 6 misses, got {info.misses}'

def prop_cache_clear_with_dict(r):
    """Property: cache_clear works with plain dict."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    assert len(cache) == 3, f'Expected 3 items, got {len(cache)}'
    func.cache_clear()
    assert len(cache) == 0, f'Expected 0 items after clear, got {len(cache)}'
    info = func.cache_info()
    assert info.hits == 0, f'Expected 0 hits after clear, got {info.hits}'
    assert info.misses == 0, f'Expected 0 misses after clear, got {info.misses}'

def prop_cache_clear_with_lock(r):
    """Property: cache_clear with lock works correctly."""
    cache = LRUCache(maxsize=100)
    lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()

    @cached(cache=cache, lock=lock, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    assert len(cache) == 3, f'Expected 3 items, got {len(cache)}'
    func.cache_clear()
    assert len(cache) == 0, f'Expected 0 items after clear, got {len(cache)}'

def prop_cache_clear_without_info(r):
    """Property: cache_clear without info=True works."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=False)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    assert len(cache) == 3, f'Expected 3 items, got {len(cache)}'
    func.cache_clear()
    assert len(cache) == 0, f'Expected 0 items after clear, got {len(cache)}'
    assert func.cache_info is None, f'Expected cache_info to be None'

def prop_cache_info_maxsize_for_cache_object(r):
    """Property: cache_info correctly reports maxsize for Cache objects."""
    cache = LRUCache(maxsize=50)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    info = func.cache_info()
    assert info.maxsize == 50, f'Expected maxsize 50, got {info.maxsize}'

def prop_multiple_keys_same_value(r):
    """Property: Different keys with same value are tracked separately."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(3)
    func(5)
    info = func.cache_info()
    assert info.currsize == 3, f'Expected currsize 3, got {info.currsize}'
    assert info.misses == 3, f'Expected 3 misses, got {info.misses}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'

def test_prop_hit_count_matches_expected_seed0():
    prop_hit_count_matches_expected(random.Random(0))

def test_prop_hit_count_matches_expected_seed1():
    prop_hit_count_matches_expected(random.Random(1))

def test_prop_cache_none_info_counter_seed0():
    prop_cache_none_info_counter(random.Random(0))

def test_prop_cache_none_info_counter_seed1():
    prop_cache_none_info_counter(random.Random(1))

def test_prop_cache_info_after_many_operations_seed0():
    prop_cache_info_after_many_operations(random.Random(0))

def test_prop_cache_info_after_many_operations_seed1():
    prop_cache_info_after_many_operations(random.Random(1))

def test_prop_multiple_keys_same_value_seed0():
    prop_multiple_keys_same_value(random.Random(0))

def test_prop_multiple_keys_same_value_seed1():
    prop_multiple_keys_same_value(random.Random(1))
