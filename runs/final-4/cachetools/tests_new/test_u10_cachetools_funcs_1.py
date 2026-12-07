"""Test u10_cachetools_funcs - cached decorator hit/miss counting"""
from cachetools import cached
from cachetools import *
import pytest
from cachetools import LRUCache, cached

def test_cached_hit_count_increments():
    """Test that cached decorator increments hit count on cache hits."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def my_func(x):
        return x * 2
    result1 = my_func(1)
    info1 = my_func.cache_info()
    assert result1 == 2
    assert info1.hits == 0
    result2 = my_func(1)
    info2 = my_func.cache_info()
    assert result2 == 2
    assert info2.hits == 1
