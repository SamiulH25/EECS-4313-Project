from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
from cachetools import cached, LRUCache

def test_hit_count_stays_same_on_cache_hit():
    """Verify that a cache hit does not increment the hits counter."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    result1 = func(1)
    assert result1 == 2
    result2 = func(1)
    assert result2 == 2
    info = func.cache_info()
    assert info.hits == 1, f'Expected hits=1, got hits={info.hits}'
    assert info.misses == 1
