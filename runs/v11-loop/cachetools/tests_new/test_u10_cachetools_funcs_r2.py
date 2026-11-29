import random
'Tests for cachetools.cached decorator edge cases and counter tracking.'
from cachetools import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from random import Random
from cachetools import cached, LRUCache, keys

class SimpleCache:
    """Plain dict-based cache for reference testing."""

    def __init__(self):
        self._data = {}

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        return self._data.get(key, default)

    def setdefault(self, key, value):
        return self._data.setdefault(key, value)

    def clear(self):
        self._data.clear()

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

class CacheInfo:
    """Simple cache info class for reference."""

    def __init__(self, hits, misses, maxsize, currsize):
        self.hits = hits
        self.misses = misses
        self.maxsize = maxsize
        self.currsize = currsize

    def __repr__(self):
        return f'CacheInfo(hits={self.hits}, misses={self.misses}, maxsize={self.maxsize}, currsize={self.currsize})'

@settings(max_examples=200)
def prop_cache_info_is_callable_when_info_true(r):
    """When info=True, cache_info should be callable."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    assert callable(test_func.cache_info), 'cache_info should be callable when info=True'
    test_func(1)
    test_func(2)
    info = test_func.cache_info()
    assert info is not None, 'cache_info() should return something'
    assert hasattr(info, 'hits'), 'cache_info should have hits attribute'
    assert hasattr(info, 'misses'), 'cache_info should have misses attribute'

@settings(max_examples=200)
def prop_cache_info_is_none_when_info_false(r):
    """When info=False (default), cache_info should be None."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=False)
    def test_func(x):
        return x * 2
    assert test_func.cache_info is None, 'cache_info should be None when info=False'

@settings(max_examples=200)
def prop_hit_count_increments_on_cache_hit(r):
    """Hit count should increment when cache hit occurs."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 0, f'First call should be a miss, got hits={info.hits}'
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 1, f'Second call should be a hit, got hits={info.hits}'
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 2, f'Third call should be a hit, got hits={info.hits}'

@settings(max_examples=200)
def prop_miss_count_increments_on_cache_miss(r):
    """Miss count should increment when cache miss occurs."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    info = test_func.cache_info()
    assert info.misses == 1, f'First call should be a miss, got misses={info.misses}'
    test_func(1)
    test_func(2)
    info = test_func.cache_info()
    assert info.misses == 2, f'Second miss should increment, got misses={info.misses}'

@settings(max_examples=200)
def prop_cache_info_counters_reset_on_clear(r):
    """After cache_clear, counters should be reset to 0."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(2)
    test_func(1)
    info_before = test_func.cache_info()
    test_func.cache_clear()
    info_after = test_func.cache_info()
    assert info_after.hits == 0, f'hits should be 0 after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'misses should be 0 after clear, got {info_after.misses}'

@settings(max_examples=200)
def prop_cache_info_with_plain_dict_info_true(r):
    """When using plain dict with info=True, cache_info should work."""
    cache = {}

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    assert callable(test_func.cache_info), 'cache_info should be callable with plain dict'
    test_func(1)
    test_func(2)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses, got {info.misses}'

@settings(max_examples=200)
def prop_cache_info_with_plain_dict_info_false(r):
    """When using plain dict with info=False, cache_info should be None."""
    cache = {}

    @cached(cache=cache, info=False)
    def test_func(x):
        return x * 2
    assert test_func.cache_info is None, 'cache_info should be None with info=False'

@settings(max_examples=200)
def prop_cache_info_with_none_cache_info_true(r):
    """When cache=None and info=True, cache_info should be callable."""

    @cached(cache=None, info=True)
    def test_func(x):
        return x * 2
    assert callable(test_func.cache_info), 'cache_info should be callable with cache=None'
    test_func(1)
    test_func(2)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 0, f'Expected 0 hits with cache=None, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses with cache=None, got {info.misses}'

@settings(max_examples=200)
def prop_cache_info_with_none_cache_info_false(r):
    """When cache=None and info=False, cache_info should be None."""

    @cached(cache=None, info=False)
    def test_func(x):
        return x * 2
    assert test_func.cache_info is None, 'cache_info should be None with cache=None and info=False'

def test_hit_count_after_single_hit():
    """Test that a single repeated call registers as 1 hit."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(1)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 2, f'Expected 2 hits, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

def test_miss_count_after_multiple_misses():
    """Test that multiple different keys register as misses."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(2)
    test_func(3)
    test_func(1)
    info = test_func.cache_info()
    assert info.misses == 3, f'Expected 3 misses, got {info.misses}'
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'

def test_cache_info_with_none_cache():
    """Test cache_info behavior when cache=None."""

    @cached(cache=None, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(2)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 0, f'Expected 0 hits with cache=None, got {info.hits}'
    assert info.misses == 3, f'Expected 3 misses with cache=None, got {info.misses}'

def test_cache_info_with_custom_key():
    """Test cache_info with custom key function."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, key=lambda x: x % 3, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(4)
    test_func(2)
    test_func(2)
    test_func(5)
    info = test_func.cache_info()
    assert info.hits == 3, f'Expected 3 hits, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses, got {info.misses}'

def test_cache_info_with_lock_and_none_cache():
    """Test cache_info with lock and cache=None."""
    from threading import Lock
    lock = Lock()

    @cached(cache=None, lock=lock, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(2)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'
    assert info.misses == 3, f'Expected 3 misses, got {info.misses}'

def test_cache_info_with_decorator_with_args():
    """Test cache_info with decorator using explicit arguments."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True, key=keys.hashkey, lock=None)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(2)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses, got {info.misses}'

def test_cache_info_with_decorator_with_info_true():
    """Test cache_info with decorator using info=True explicitly."""
    cache = LRUCache(maxsize=16)

    @cached(cache=cache, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(2)
    test_func(1)
    info = test_func.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses, got {info.misses}'

def test_prop_hit_count_increments_on_cache_hit_seed0():
    prop_hit_count_increments_on_cache_hit(random.Random(0))

def test_prop_hit_count_increments_on_cache_hit_seed1():
    prop_hit_count_increments_on_cache_hit(random.Random(1))

def test_prop_cache_info_with_plain_dict_info_true_seed0():
    prop_cache_info_with_plain_dict_info_true(random.Random(0))

def test_prop_cache_info_with_plain_dict_info_true_seed1():
    prop_cache_info_with_plain_dict_info_true(random.Random(1))
