"""Tests for cachetools.cached decorator - exposing bugs at risk points."""
from cachetools import cached
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import LRUCache, cached, keys
from collections import OrderedDict

def test_hit_counter_increments():
    """Test that hits counter increments on cache hit (L686 should be hits+=1)."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    f(1)
    f(2)
    f(1)
    info = f.cache_info()
    assert info.hits == 2, f'Expected hits=2, got {info.hits}'
    assert info.misses == 2, f'Expected misses=2, got {info.misses}'

def test_cache_info_with_lrucache():
    """Test cache_info returns correct values for LRUCache."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def f(x):
        return x
    f(1)
    f(1)
    f(2)
    info = f.cache_info()
    assert info.hits == 1
    assert info.misses == 2
    assert info.maxsize == 10
    assert info.currsize == 2

def test_cache_info_with_dict():
    """Test cache_info returns correct values for dict cache."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x
    f(1)
    f(1)
    f(2)
    info = f.cache_info()
    assert info.hits == 1
    assert info.misses == 2
    assert info.maxsize is None
    assert info.currsize == 2

def test_multiple_calls_hit_miss_counting():
    """Test hit/miss counting with multiple calls."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x
    f(1)
    f(1)
    f(2)
    f(1)
    f(3)
    info = f.cache_info()
    assert info.hits == 2, f'Expected hits=2, got {info.hits}'
    assert info.misses == 3, f'Expected misses=3, got {info.misses}'

@given(st.lists(st.integers(-10, 10), min_size=0, max_size=15))
def test_cache_info_consistency(cache_values):
    """Test cache_info consistency with random inputs."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x
    for val in cache_values:
        f(val)
    info = f.cache_info()
    assert info.currsize == len(set(cache_values))
    assert info.hits + info.misses == len(cache_values)
