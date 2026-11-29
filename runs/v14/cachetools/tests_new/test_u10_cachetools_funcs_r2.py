"""Test cases for cachetools.cached decorator - focusing on hit/miss counting and info tracking."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
import random
from cachetools import cached, LRUCache
from collections import OrderedDict

def prop_hit_counting_consistency(r):
    """Hits should increment on cache hits, not stay constant."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    result1 = func(1)
    info1 = func.cache_info()
    result2 = func(1)
    info2 = func.cache_info()
    assert info2.hits == info1.hits + 1, f'Expected hits to increment: {info1.hits} -> {info2.hits}'

def prop_miss_counting_consistency(r):
    """Misses should increment on cache misses."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    func(2)
    info2 = func.cache_info()
    assert info2.misses == info1.misses + 1, f'Expected misses to increment: {info1.misses} -> {info2.misses}'

def prop_cache_clear_resets_counters(r):
    """cache_clear() should reset hits and misses to 0."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(5):
        func(i)
    info_before = func.cache_info()
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, f'Expected hits to reset to 0, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected misses to reset to 0, got {info_after.misses}'

def prop_cache_info_maxsize_for_dict(r):
    """For dict cache, maxsize should be None (not 0 or 1)."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    info = func.cache_info()
    assert info.maxsize is None, f'Expected maxsize=None for dict cache, got {info.maxsize}'

def prop_cache_info_currsize_for_dict(r):
    """For dict cache, currsize should match len(cache)."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(3):
        func(i)
    info = func.cache_info()
    assert info.currsize == len(cache), f'Expected currsize={len(cache)}, got {info.currsize}'

def prop_none_cache_no_counters(r):
    """When cache=None, cache_info() should still work with maxsize=0, currsize=1."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    info = func.cache_info()
    assert info.maxsize == 0, f'Expected maxsize=0 for None cache, got {info.maxsize}'
    assert info.currsize == 1, f'Expected currsize=1 for None cache, got {info.currsize}'

def test_cache_clear_with_none_cache():
    """Test that cache_clear() works with cache=None."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0, 'Hits should reset to 0 after clear'
    assert info_after.misses == 0, 'Misses should reset to 0 after clear'

def test_multiple_keys_hit_miss_counting():
    """Test hit/miss counting with multiple different keys."""
    cache = OrderedDict()

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info1 = func.cache_info()
    func(2)
    info2 = func.cache_info()
    func(1)
    info3 = func.cache_info()
    func(3)
    info4 = func.cache_info()
    func(2)
    info5 = func.cache_info()
    assert info5.misses == 3, f'Expected 3 misses, got {info5.misses}'
    assert info5.hits == 2, f'Expected 2 hits, got {info5.hits}'

def test_prop_hit_counting_consistency_seed0():
    prop_hit_counting_consistency(random.Random(0))

def test_prop_hit_counting_consistency_seed1():
    prop_hit_counting_consistency(random.Random(1))
