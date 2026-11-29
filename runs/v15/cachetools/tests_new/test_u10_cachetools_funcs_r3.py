"""Tests for cachetools.cached decorator - state management and counter bugs."""
from cachetools import *
import functools
import random
from collections import OrderedDict
from cachetools import cached, LRUCache, keys

def prop_hit_counter_increments_on_cache_hit(r):
    """Hit counter should increment on each cache hit when info=True."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    result2 = func(1)
    info2 = func.cache_info()
    assert info2.hits == info1.hits + 1, f'Expected hits to increase from {info1.hits} to {info2.hits}'

def prop_miss_counter_increments_on_cache_miss(r):
    """Miss counter should increment on each cache miss when info=True."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    result2 = func(2)
    info2 = func.cache_info()
    assert info2.misses == info1.misses + 1, f'Expected misses to increase from {info1.misses} to {info2.misses}'

def prop_cache_clear_resets_counters_to_zero(r):
    """cache_clear() should reset both hit and miss counters to zero."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(10):
        func(i)
    info_before = func.cache_info()
    assert info_before.hits > 0 or info_before.misses > 0
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'Expected hits to be 0 after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected misses to be 0 after clear, got {info_after.misses}'

def prop_cache_info_with_dict_cache(r):
    """Cache info should work with plain dict as cache."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    func(1)
    info2 = func.cache_info()
    assert info2.hits == info1.hits + 1, f'Expected hits to increase'
    assert info2.misses == info1.misses + 1, f'Expected misses to increase'

def prop_cache_info_with_plain_mapping(r):
    """Cache info should work with any mapping type."""
    cache = {'a': 1, 'b': 2}

    @cached(cache=cache, info=True)
    def func(key):
        return cache[key]
    func('a')
    info1 = func.cache_info()
    func('a')
    info2 = func.cache_info()
    assert info2.hits == info1.hits + 1, f'Expected hits to increase'

def prop_cache_info_with_none_cache(r):
    """When cache=None, no storage occurs but counters still track."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    result2 = func(1)
    info2 = func.cache_info()

def prop_cache_info_maxsize_for_cache_object(r):
    """cache_info().maxsize should return the cache's maxsize."""
    cache = LRUCache(maxsize=50)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    info = func.cache_info()
    assert info.maxsize == 50, f'Expected maxsize 50, got {info.maxsize}'

def prop_cache_info_currsize_matches_len(r):
    """cache_info().currsize should match len(cache)."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(10):
        func(i)
    info = func.cache_info()
    assert info.currsize == len(cache), f'Expected currsize {len(cache)}, got {info.currsize}'

def prop_hit_miss_ratio_after_multiple_calls(r):
    """After multiple calls, hit/miss ratio should reflect actual cache behavior."""
    cache = LRUCache(maxsize=5)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(20):
        func(i)
    info = func.cache_info()
    assert info.misses >= 1, 'Should have at least one miss'
    assert info.hits >= 1, 'Should have at least one hit'

def prop_cache_info_accumulates_correctly_after_many_ops(r):
    """Hit and miss counters should accumulate correctly over many operations."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    ops = [1, 2, 3, 1, 4, 5, 1, 2, 3, 6, 7, 1, 2, 3, 8, 9, 1, 2, 3, 10, 11, 1, 2, 3]
    for op in ops:
        func(op)
    info = func.cache_info()
    expected_misses = len(set(ops))
    assert info.misses == expected_misses, f'Expected {expected_misses} misses, got {info.misses}'

def prop_cache_info_hits_on_repeated_access(r):
    """Repeated access to same key should increment hit counter each time."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(5)
    info1 = func.cache_info()
    for _ in range(5):
        func(5)
    info2 = func.cache_info()
    assert info2.hits == info1.hits + 5, f'Expected 5 more hits, got {info2.hits - info1.hits}'

def prop_cache_info_with_lock_and_info(r):
    """Cache info should work when lock is provided and info=True."""
    from threading import Lock
    lock = Lock()
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, lock=lock, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    func(1)
    info2 = func.cache_info()
    assert info2.hits == info1.hits + 1, f'Expected hits to increase'

def prop_cache_info_with_lock_resets_on_clear(r):
    """cache_clear() should reset counters when lock is provided."""
    from threading import Lock
    lock = Lock()
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, lock=lock, info=True)
    def func(x):
        return x * 2
    for i in range(10):
        func(i)
    info_before = func.cache_info()
    assert info_before.hits > 0 or info_before.misses > 0
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'Expected hits to be 0 after clear'
    assert info_after.misses == 0, f'Expected misses to be 0 after clear'

def prop_decorator_without_info_no_counters(r):
    """When info=False, no cache_info() should be available."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=False)
    def func(x):
        return x * 2
    assert not hasattr(func, 'cache_info') or func.cache_info is None

def prop_decorator_with_info_has_cache_info(r):
    """When info=True, cache_info() should be available."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    assert hasattr(func, 'cache_info') and func.cache_info is not None

def prop_decorator_with_info_has_cache_clear(r):
    """When info=True, cache_clear() should be available."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    assert hasattr(func, 'cache_clear') and func.cache_clear is not None

def prop_decorator_without_info_has_cache_clear(r):
    """When info=False, cache_clear() should still be available."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=False)
    def func(x):
        return x * 2
    assert hasattr(func, 'cache_clear') and func.cache_clear is not None

def prop_cache_clear_without_info_resets_cache(r):
    """cache_clear() should clear the cache even when info=False."""
    cache = LRUCache(maxsize=100)

    @cached(cache=cache, info=False)
    def func(x):
        return x * 2
    for i in range(10):
        func(i)
    assert len(cache) > 0, 'Cache should have items'
    func.cache_clear()
    assert len(cache) == 0, 'Cache should be empty after clear'

def prop_cache_info_returns_tuple_with_four_values(r):
    """cache_info() should return a tuple with 4 values: (hits, misses, maxsize, currsize)."""
    cache = LRUCache(maxsize=50)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert isinstance(info, tuple), f'Expected tuple, got {type(info)}'
    assert len(info) == 4, f'Expected 4 values, got {len(info)}'
    assert info[0] >= 0, f'Expected hits >= 0, got {info[0]}'
    assert info[1] >= 0, f'Expected misses >= 0, got {info[1]}'

def test_prop_hit_counter_increments_on_cache_hit_seed0():
    prop_hit_counter_increments_on_cache_hit(random.Random(0))

def test_prop_hit_counter_increments_on_cache_hit_seed1():
    prop_hit_counter_increments_on_cache_hit(random.Random(1))

def test_prop_cache_info_with_plain_mapping_seed0():
    prop_cache_info_with_plain_mapping(random.Random(0))

def test_prop_cache_info_with_plain_mapping_seed1():
    prop_cache_info_with_plain_mapping(random.Random(1))

def test_prop_cache_info_hits_on_repeated_access_seed0():
    prop_cache_info_hits_on_repeated_access(random.Random(0))

def test_prop_cache_info_hits_on_repeated_access_seed1():
    prop_cache_info_hits_on_repeated_access(random.Random(1))
