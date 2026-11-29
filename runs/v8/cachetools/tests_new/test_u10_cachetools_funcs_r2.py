from cachetools import cached
from cachetools import *
import pytest
from hypothesis import given, strategies as st
import collections.abc
from cachetools import LRUCache, cached, keys

def test_hit_counter_exact_count():
    """Test that hit counter increments exactly once per hit."""
    mycache = LRUCache(maxsize=100)

    @cached(cache=mycache, info=True)
    def func(x):
        return x * 3
    func(1)
    info = func.cache_info()
    assert info.hits == 0, f'Expected hits=0 after first call, got {info.hits}'
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1 after second call, got {info.hits}'
    func(1)
    info = func.cache_info()
    assert info.hits == 2, f'Expected hits=2 after third call, got {info.hits}'

def test_cache_clear_none_cache_sets_to_one():
    """Test that cache_clear sets counters to 1 when cache is None."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 10
    info = func.cache_info()
    assert info.hits == 0, f'Expected initial hits=0, got {info.hits}'
    assert info.misses == 0, f'Expected initial misses=0, got {info.misses}'
    func(5)
    info = func.cache_info()
    assert info.misses == 1, f'Expected misses=1 after call, got {info.misses}'
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1 after clear, got {info.hits}'
    assert info.misses == 1, f'Expected misses=1 after clear, got {info.misses}'
