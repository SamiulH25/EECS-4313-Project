"""Tests for cachetools.cached decorator with focus on hit/miss counting and cache behavior."""
from cachetools import *
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
from cachetools import cached, LRUCache, keys

def test_hit_counting_with_info():
    """Test that hits are counted correctly when info=True."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(1)
    f(2)
    f(1)
    info = f.cache_info()
    assert info.hits == 2
    assert info.misses == 2

def test_cache_clear_resets_counters():
    """Test that cache_clear resets hit/miss counters."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(1)
    f(2)
    info_before = f.cache_info()
    assert info_before.hits == 1
    assert info_before.misses == 2
    f.cache_clear()
    info_after = f.cache_info()
    assert info_after.hits == 0
    assert info_after.misses == 0

def test_cache_info_with_non_cache_mapping():
    """Test cache_info with plain dict (not LRUCache)."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(1)
    info = f.cache_info()
    assert info.maxsize is None
    assert info.currsize == 1
    assert info.hits == 1
    assert info.misses == 1

def test_cache_info_with_LRUCache():
    """Test cache_info with LRUCache implementation."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(1)
    f(2)
    info = f.cache_info()
    assert info.maxsize == 10
    assert info.currsize == 2
    assert info.hits == 1
    assert info.misses == 2

def test_cache_info_with_mapping():
    """Test cache_info with plain Mapping (dict)."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(2)
    f(1)
    info = f.cache_info()
    assert info.maxsize is None
    assert info.currsize == 2
    assert info.hits == 1
    assert info.misses == 2

def test_cache_info_with_custom_key_function():
    """Test cache_info with a custom key function."""
    cache = {}

    def my_key(x):
        return x % 10

    @cached(cache=cache, key=my_key, info=True)
    def f(x):
        return x * 2
    f(1)
    f(11)
    f(2)
    info = f.cache_info()
    assert info.hits == 1
    assert info.misses == 2
    assert 1 in cache
    assert 2 in cache
