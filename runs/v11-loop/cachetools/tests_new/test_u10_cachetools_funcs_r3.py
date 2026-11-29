"""Tests for cachetools.cached decorator - round 3."""
from cachetools import *
import functools
from collections import OrderedDict
from cachetools import cached, LRUCache, keys

def prop_hit_count_increments_on_cache_hit(r):
    """Hit counter should increment on cache hits, not stay at 0."""
    import random
    cache = OrderedDict()
    calls = []

    @cached(cache=cache, info=True)
    def func(x):
        calls.append(('call', x))
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    assert info1.hits == 0, f'First call should be miss (hits=0), got hits={info1.hits}'
    assert info1.misses == 1, f'First call should be miss (misses=1), got misses={info1.misses}'
    result2 = func(1)
    info2 = func.cache_info()
    assert info2.hits == 1, f'Second call should be hit (hits=1), got hits={info2.hits}'
    assert info2.misses == 1, f'Second call should not add to misses (misses=1), got misses={info2.misses}'
    result3 = func(2)
    info3 = func.cache_info()
    assert info3.hits == 1, f'Third call should not add to hits (hits=1), got hits={info3.hits}'
    assert info3.misses == 2, f'Third call should add to misses (misses=2), got misses={info3.misses}'

def prop_miss_count_after_single_miss(r):
    """After a single miss, misses should be 1."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1, f'Single miss should result in misses=1, got {info.misses}'

def prop_cache_clear_resets_counters(r):
    """cache_clear should reset hits and misses to 0."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info_before = func.cache_info()
    assert info_before.hits == 1
    assert info_before.misses == 1
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'After clear hits should be 0, got {info_after.hits}'
    assert info_after.misses == 0, f'After clear misses should be 0, got {info_after.misses}'

def prop_cache_info_with_none_cache_info_true(r):
    """When cache=None and info=True, should track misses correctly."""
    calls = []

    @cached(cache=None, info=True)
    def func(x):
        calls.append(x)
        return x * 2
    func(1)
    info1 = func.cache_info()
    assert info1.misses == 1, f'First call should be miss, got misses={info1.misses}'
    func(1)
    info2 = func.cache_info()
    assert info2.misses == 2, f'Second call should be miss, got misses={info2.misses}'
    func(2)
    info3 = func.cache_info()
    assert info3.misses == 3, f'Third call should be miss, got misses={info3.misses}'

def prop_cache_info_with_none_cache_info_false(r):
    """When cache=None and info=False, cache_info should be None."""
    calls = []

    @cached(cache=None, info=False)
    def func(x):
        calls.append(x)
        return x * 2
    assert func.cache_info is None, 'cache_info should be None when info=False'
    result = func(1)
    assert result == 2

def prop_cache_info_with_plain_dict_info_true(r):
    """When using plain dict and info=True, should track hits correctly."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    assert info1.hits == 0, f'First call should be miss, got hits={info1.hits}'
    assert info1.misses == 1, f'First call should be miss, got misses={info1.misses}'
    func(1)
    info2 = func.cache_info()
    assert info2.hits == 1, f'Second call should be hit, got hits={info2.hits}'
    assert info2.misses == 1, f'Second call should not add to misses, got misses={info2.misses}'

def prop_cache_info_with_plain_dict_info_false(r):
    """When using plain dict and info=False, cache_info should be None."""
    cache = {}

    @cached(cache=cache, info=False)
    def func(x):
        return x * 2
    assert func.cache_info is None, 'cache_info should be None when info=False'
    result = func(1)
    assert result == 2

def prop_no_cache_info_true_behavior(r):
    """When info=True but cache is None, should still track misses."""
    calls = []

    @cached(cache=None, info=True)
    def func(x):
        calls.append(x)
        return x * 2
    func(1)
    func(1)
    func(2)
    info = func.cache_info()
    assert info.misses == 3, f'With cache=None, all calls should be misses, got {info.misses}'
    assert info.hits == 0, f'With cache=None, no calls should be hits, got {info.hits}'

def prop_cache_info_counters_reset_on_clear(r):
    """cache_clear should reset counters."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    func(2)
    info_before = func.cache_info()
    assert info_before.misses == 2
    assert info_before.hits == 1
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.misses == 0
    assert info_after.hits == 0

def test_hit_count_after_single_hit():
    """Test that a single cache hit increments the hit counter."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1
    assert info.hits == 0
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 1

def test_cache_info_with_decorator_with_args():
    """Test cache_info works with decorator arguments."""
    cache = OrderedDict()

    @cached(cache=cache, key=keys.hashkey, lock=None, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 1
    assert info.misses == 1

def test_cache_info_with_lock_and_none_cache():
    """Test cache_info with lock and cache=None."""
    from threading import Lock
    lock = Lock()

    @cached(cache=None, lock=lock, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.misses == 2
    assert info.hits == 0

def test_cache_info_with_none_cache():
    """Test cache_info with cache=None."""
    calls = []

    @cached(cache=None, info=True)
    def func(x):
        calls.append(x)
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.misses == 2
    assert info.hits == 0

def test_cache_clear_with_info_true():
    """Test cache_clear resets counters when info=True."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info_before = func.cache_info()
    assert info_before.hits == 1
    assert info_before.misses == 1
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0
    assert info_after.misses == 0

def test_cache_info_with_custom_key():
    """Test cache_info with custom key function."""
    cache = OrderedDict()

    def custom_key(x):
        return f'key_{x}'

    @cached(cache=cache, key=custom_key, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 1
    assert info.misses == 1
    assert func.cache_key == custom_key

def test_cache_info_with_lru_cache():
    """Test cache_info with LRU cache."""
    cache = LRUCache(maxsize=2)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    info = func.cache_info()
    assert info.hits == 0
    assert info.misses == 2
    func(1)
    info = func.cache_info()
    assert info.hits == 1
    assert info.misses == 2

def test_cache_info_with_lru_cache_info_true_after_hit():
    """Test cache_info with LRU cache and info=True after a hit."""
    cache = LRUCache(maxsize=2)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 1
    assert info.misses == 1

def test_cache_info_with_lru_cache_info_true_after_multiple_hits():
    """Test cache_info with LRU cache and info=True after multiple hits."""
    cache = LRUCache(maxsize=2)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    func(1)
    func(2)
    func(2)
    info = func.cache_info()
    assert info.hits == 3
    assert info.misses == 2
