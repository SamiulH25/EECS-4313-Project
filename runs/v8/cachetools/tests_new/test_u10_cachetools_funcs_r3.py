from cachetools import cached
from cachetools import *
import pytest
from cachetools import LRUCache, cached as cached_decorator, keys
from hypothesis import given, strategies as st

def test_hit_miss_ratio_boundary():
    """Test exact hit/miss counts after a sequence of operations."""
    cache = {}

    @cached(cache=cache, lock=None, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    assert test_func.cache_info().misses == 1
    test_func(1)
    test_func(1)
    test_func(1)
    info = test_func.cache_info()
    assert info.misses == 1, f'Misses changed to {info.misses}'
    assert info.hits == 3, f'Hits changed to {info.hits}'

def test_cache_clear_resets_counters():
    """Verify cache_clear resets both hits and misses to zero."""
    cache = {}

    @cached(cache=cache, lock=None, info=True)
    def test_func(x):
        return x * 2
    test_func(1)
    test_func(1)
    test_func(2)
    test_func(2)
    info_before = test_func.cache_info()
    assert info_before.hits == 2
    assert info_before.misses == 2
    test_func.cache_clear()
    info_after = test_func.cache_info()
    assert info_after.hits == 0, f'Hits not reset: {info_after.hits}'
    assert info_after.misses == 0, f'Misses not reset: {info_after.misses}'
