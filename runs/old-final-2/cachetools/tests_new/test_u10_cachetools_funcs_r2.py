"""Tests for cachetools.cached decorator - targeting risk points."""
from cachetools import *
from cachetools import cached, LRUCache
import functools
from collections import OrderedDict

def make_ref_func():
    """Reference function for comparison."""
    return 42

def test_cache_none_misses_count_one_per_call():
    """Test that misses increment by 1, not 2, when cache=None."""

    @cached(cache=None, info=True)
    def f():
        return 1
    assert f.cache_info().misses == 0
    f()
    assert f.cache_info().misses == 1, f'Expected 1 miss, got {f.cache_info().misses}'
    f()
    assert f.cache_info().misses == 2, f'Expected 2 misses, got {f.cache_info().misses}'

def test_cache_none_hits_not_counted():
    """Test that hits are not counted when cache=None (no-op)."""

    @cached(cache=None, info=True)
    def f():
        return 1
    f()
    f()
    info = f.cache_info()
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses, got {info.misses}'

def test_cache_none_clear_resets_to_zero():
    """Test that cache_clear with cache=None resets counters to 0."""

    @cached(cache=None, info=True)
    def f():
        return 1
    f()
    f()
    f.cache_clear()
    info = f.cache_info()
    assert info.hits == 0, f'Expected 0 hits after clear, got {info.hits}'
    assert info.misses == 0, f'Expected 0 misses after clear, got {info.misses}'

def test_plain_dict_info_hits_counted():
    """Test that hits are properly counted for plain dict cache."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    info = f.cache_info()
    assert info.hits == 0, f'Expected 0 hits after first call, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'
    f(1)
    info = f.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

def test_plain_dict_info_misses_counted():
    """Test that misses are properly counted for plain dict cache."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(2)
    f(1)
    f(3)
    f(1)
    info = f.cache_info()
    assert info.hits == 2, f'Expected 2 hits, got {info.hits}'
    assert info.misses == 3, f'Expected 3 misses, got {info.misses}'

def test_same_key_multiple_hits():
    """Test that repeated calls with same key increment hit count."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(1)
    f(1)
    f(1)
    info = f.cache_info()
    assert info.hits == 3, f'Expected 3 hits, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'
