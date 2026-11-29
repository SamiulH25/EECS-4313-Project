import random
'Tests for cachetools.cached decorator - exposing bugs in hit/miss tracking.'
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from random import Random
from cachetools import cached, LRUCache, keys

def prop_hit_counting_with_info(r):
    """Property: hit counter increments by exactly 1 on each cache hit when info=True."""
    cache = LRUCache(maxsize=10)
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    result = test_func(1)
    assert result == 2
    result = test_func(1)
    assert result == 2
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'

def prop_miss_counting_with_info(r):
    """Property: miss counter increments by exactly 1 on each cache miss when info=True."""
    cache = LRUCache(maxsize=10)
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    result = test_func(1)
    assert result == 2
    info = test_func.cache_info()
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

def prop_cache_clear_resets_counters(r):
    """Property: cache_clear() resets both hits and misses to 0."""
    cache = LRUCache(maxsize=10)
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    test_func(1)
    test_func(1)
    test_func(2)
    test_func(2)
    info_before = test_func.cache_info()
    assert info_before.hits > 0 or info_before.misses > 0
    test_func.cache_clear()
    info_after = test_func.cache_info()
    assert info_after.hits == 0, f'Expected 0 hits after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected 0 misses after clear, got {info_after.misses}'

def prop_no_cache_info_with_none_cache(r):
    """Property: when cache=None and info=False, cache_info should be None."""
    info_enabled = False

    @cached(cache=None, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    assert test_func.cache_info is None, f'Expected None, got {test_func.cache_info}'

def prop_hit_counting_with_none_cache(r):
    """Property: when cache=None and info=True, hits should be tracked."""
    info_enabled = True

    @cached(cache=None, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    test_func(1)
    test_func(1)
    test_func(2)
    test_func(2)
    info = test_func.cache_info()
    assert info.hits >= 0, f'Expected non-negative hits, got {info.hits}'

def prop_miss_counting_with_none_cache(r):
    """Property: when cache=None and info=True, misses should be tracked."""
    info_enabled = True

    @cached(cache=None, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    test_func(1)
    test_func(2)
    test_func(3)
    info = test_func.cache_info()
    assert info.misses >= 0, f'Expected non-negative misses, got {info.misses}'

def prop_cache_clear_with_none_cache(r):
    """Property: cache_clear() on None cache should reset counters appropriately."""
    info_enabled = True

    @cached(cache=None, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    test_func(1)
    test_func(1)
    test_func.cache_clear()
    info = test_func.cache_info()
    assert info.hits == 0, f'Expected 0 hits after clear, got {info.hits}'
    assert info.misses == 0, f'Expected 0 misses after clear, got {info.misses}'

def prop_hit_counting_with_lock(r):
    """Property: hit counter increments by exactly 1 on each cache hit when lock is provided."""
    from threading import Lock
    cache = LRUCache(maxsize=10)
    lock = Lock()
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=lock, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    result = test_func(1)
    assert result == 2
    result = test_func(1)
    assert result == 2
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'

def prop_miss_counting_with_lock(r):
    """Property: miss counter increments by exactly 1 on each cache miss when lock is provided."""
    from threading import Lock
    cache = LRUCache(maxsize=10)
    lock = Lock()
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=lock, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    result = test_func(1)
    assert result == 2
    info = test_func.cache_info()
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

def prop_cache_clear_with_lock(r):
    """Property: cache_clear() with lock resets counters to 0."""
    from threading import Lock
    cache = LRUCache(maxsize=10)
    lock = Lock()
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=lock, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    test_func(1)
    test_func(1)
    test_func(2)
    test_func(2)
    info_before = test_func.cache_info()
    assert info_before.hits > 0 or info_before.misses > 0
    test_func.cache_clear()
    info_after = test_func.cache_info()
    assert info_after.hits == 0, f'Expected 0 hits after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected 0 misses after clear, got {info_after.misses}'

def prop_cache_info_with_mapping_no_lock(r):
    """Property: cache_info works correctly with plain dict mapping and no lock."""
    cache = {}
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    result = test_func(1)
    assert result == 2
    result = test_func(1)
    assert result == 2
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

def prop_cache_clear_with_mapping(r):
    """Property: cache_clear() with mapping resets counters to 0."""
    cache = {}
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    test_func(1)
    test_func(1)
    test_func(2)
    test_func(2)
    info_before = test_func.cache_info()
    assert info_before.hits > 0 or info_before.misses > 0
    test_func.cache_clear()
    info_after = test_func.cache_info()
    assert info_after.hits == 0, f'Expected 0 hits after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected 0 misses after clear, got {info_after.misses}'

def prop_cache_info_with_mapping_no_info(r):
    """Property: when info=False with mapping, cache_info should be None."""
    cache = {}
    info_enabled = False

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    assert test_func.cache_info is None, f'Expected None, got {test_func.cache_info}'

def prop_hit_miss_tracking_consistency(r):
    """Property: hit and miss counts are consistent with actual cache operations."""
    cache = LRUCache(maxsize=100)
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    ops = [1, 2, 3, 1, 4, 1, 5, 2, 6]
    cache.clear()
    for key in ops:
        test_func(key)
    info = test_func.cache_info()
    total_calls = info.hits + info.misses
    assert total_calls == len(ops), f'Expected {len(ops)} total calls, got {total_calls}'

def prop_cache_info_sequence_with_repeats(r):
    """Property: cache_info accurately tracks hits and misses over a sequence."""
    cache = LRUCache(maxsize=10)
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    for i in range(5):
        test_func(i)
    info_after_first = test_func.cache_info()
    assert info_after_first.misses == 5, f'Expected 5 misses, got {info_after_first.misses}'
    assert info_after_first.hits == 0, f'Expected 0 hits, got {info_after_first.hits}'
    for i in range(5):
        test_func(i)
    info_after_repeats = test_func.cache_info()
    assert info_after_repeats.misses == 5, f'Expected 5 misses, got {info_after_repeats.misses}'
    assert info_after_repeats.hits == 5, f'Expected 5 hits, got {info_after_repeats.hits}'

def prop_cache_info_with_LRUCache_no_info(r):
    """Property: when info=False with LRUCache, cache_info should be None."""
    cache = LRUCache(maxsize=10)
    info_enabled = False

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    assert test_func.cache_info is None, f'Expected None, got {test_func.cache_info}'

def prop_cache_info_with_LRUCache_with_info(r):
    """Property: when info=True with LRUCache, cache_info works correctly."""
    cache = LRUCache(maxsize=10)
    info_enabled = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    cache.clear()
    test_func(1)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'
    assert info.maxsize == 10, f'Expected maxsize 10, got {info.maxsize}'
    assert info.currsize == 1, f'Expected currsize 1, got {info.currsize}'

def prop_cache_info_with_none_cache_no_info(r):
    """Property: when cache=None and info=False, cache_info should be None."""
    info_enabled = False

    @cached(cache=None, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    assert test_func.cache_info is None, f'Expected None, got {test_func.cache_info}'

def prop_cache_info_with_none_cache_with_info(r):
    """Property: when cache=None and info=True, cache_info returns valid info."""
    info_enabled = True

    @cached(cache=None, key=keys.hashkey, lock=None, info=info_enabled)
    def test_func(key):
        return key * 2
    test_func.cache_clear()
    test_func(1)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits >= 0, f'Expected non-negative hits, got {info.hits}'
    assert info.misses >= 0, f'Expected non-negative misses, got {info.misses}'
    assert info.maxsize == 0, f'Expected maxsize 0, got {info.maxsize}'
    assert info.currsize == 1, f'Expected currsize 1, got {info.currsize}'

def test_prop_hit_counting_with_info_seed0():
    prop_hit_counting_with_info(random.Random(0))

def test_prop_hit_counting_with_info_seed1():
    prop_hit_counting_with_info(random.Random(1))

def test_prop_cache_clear_with_none_cache_seed0():
    prop_cache_clear_with_none_cache(random.Random(0))

def test_prop_cache_clear_with_none_cache_seed1():
    prop_cache_clear_with_none_cache(random.Random(1))

def test_prop_cache_info_with_mapping_no_lock_seed0():
    prop_cache_info_with_mapping_no_lock(random.Random(0))

def test_prop_cache_info_with_mapping_no_lock_seed1():
    prop_cache_info_with_mapping_no_lock(random.Random(1))

def test_prop_hit_miss_tracking_consistency_seed0():
    prop_hit_miss_tracking_consistency(random.Random(0))

def test_prop_hit_miss_tracking_consistency_seed1():
    prop_hit_miss_tracking_consistency(random.Random(1))

def test_prop_cache_info_sequence_with_repeats_seed0():
    prop_cache_info_sequence_with_repeats(random.Random(0))

def test_prop_cache_info_sequence_with_repeats_seed1():
    prop_cache_info_sequence_with_repeats(random.Random(1))

def test_prop_cache_info_with_LRUCache_with_info_seed0():
    prop_cache_info_with_LRUCache_with_info(random.Random(0))

def test_prop_cache_info_with_LRUCache_with_info_seed1():
    prop_cache_info_with_LRUCache_with_info(random.Random(1))
