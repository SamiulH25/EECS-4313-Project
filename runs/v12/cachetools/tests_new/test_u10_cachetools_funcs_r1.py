import random
from cachetools import cached
from cachetools import *
import pytest
import hypothesis
from hypothesis import given, strategies as st
from collections.abc import Mapping
from cachetools import LRUCache, cached, keys

def prop_counter_reset_zero(r):
    """When cache is None and info=True, cache_clear should reset hits and misses to 0."""
    cache = None
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'After clear, expected hits=0, got {info_after.hits}'
    assert info_after.misses == 0, f'After clear, expected misses=0, got {info_after.misses}'

def prop_cache_none_misses_increment_by_one(r):
    """When cache is None and info=True, each call should increment misses by exactly 1."""
    cache = None
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    for _ in range(10):
        func(r.randint(1, 100))
    info = func.cache_info()
    expected_misses = 10
    assert info.misses == expected_misses, f'Expected misses={expected_misses}, got {info.misses}'

def prop_cache_none_hits_not_increased(r):
    """When cache is None, hits should never be incremented (no caching occurs)."""
    cache = None
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    for _ in range(5):
        func(42)
    info = func.cache_info()
    assert info.hits == 0, f'Expected hits=0 (no caching), got {info.hits}'

def prop_cache_mapping_no_maxsize_info(r):
    """When cache is a plain Mapping (not Cache subclass), maxsize should be None."""
    cache = {}
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    func(2)
    info = func.cache_info()
    assert info.maxsize is None, f'Expected maxsize=None for plain dict, got {info.maxsize}'
    assert info.currsize == 2, f'Expected currsize=2, got {info.currsize}'

def prop_cache_clear_hits_misses_reset_to_zero(r):
    """cache_clear should reset both hits and misses to 0."""
    cache = {}
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    for i in range(5):
        func(i)
    info_before = func.cache_info()
    assert info_before.misses == 5, f'Expected misses=5, got {info_before.misses}'
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'After clear, expected hits=0, got {info_after.hits}'
    assert info_after.misses == 0, f'After clear, expected misses=0, got {info_after.misses}'

def prop_lru_cache_hit_counter_increases(r):
    """For LRU cache with lock, hits should increment on cache hits."""
    cache = LRUCache(maxsize=10)
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1, got {info.hits}'

def prop_lru_cache_with_lock_hit_counter(r):
    """With lock, cache hit should increment hits counter."""
    lock = None
    cache = LRUCache(maxsize=10)
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=lock, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1, got {info.hits}'

def test_cache_none_info_true_same_key_multiple_times():
    """Test that calling with same key when cache=None still counts as miss each time."""
    cache = None
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    for _ in range(10):
        func(42)
    info = func.cache_info()
    assert info.hits == 0, f'Expected hits=0 (no caching), got {info.hits}'
    assert info.misses == 10, f'Expected misses=10, got {info.misses}'

def test_cache_hit_does_not_increase_misses():
    """Test that cache hits don't increase the miss counter."""
    cache = {}
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'
    for _ in range(5):
        func(1)
    info = func.cache_info()
    assert info.misses == 1, f'Expected misses=1 (unchanged), got {info.misses}'
    assert info.hits == 5, f'Expected hits=5, got {info.hits}'

def test_cache_with_lock_hit_counter():
    """Test that hits are properly counted when lock is used."""
    lock = None
    cache = LRUCache(maxsize=10)
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=lock, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1, got {info.hits}'
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'

def test_cache_with_different_keys():
    """Test that different keys are tracked separately."""
    cache = {}
    info_flag = True

    @cached(cache=cache, key=keys.hashkey, lock=None, info=info_flag)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    info = func.cache_info()
    assert info.currsize == 3, f'Expected currsize=3, got {info.currsize}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1, got {info.hits}'
    assert info.currsize == 3, f'Expected currsize=3, got {info.currsize}'

def test_prop_cache_none_misses_increment_by_one_seed1():
    prop_cache_none_misses_increment_by_one(random.Random(1))

def test_prop_lru_cache_hit_counter_increases_seed0():
    prop_lru_cache_hit_counter_increases(random.Random(0))

def test_prop_lru_cache_hit_counter_increases_seed1():
    prop_lru_cache_hit_counter_increases(random.Random(1))

def test_prop_lru_cache_with_lock_hit_counter_seed0():
    prop_lru_cache_with_lock_hit_counter(random.Random(0))

def test_prop_lru_cache_with_lock_hit_counter_seed1():
    prop_lru_cache_with_lock_hit_counter(random.Random(1))
