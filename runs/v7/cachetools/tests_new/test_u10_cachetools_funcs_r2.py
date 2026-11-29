from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import cached, LRUCache, TTLCache, keys
import collections.abc

class TestCachedRiskPoints:
    """Tests targeting risk points in the cached decorator implementation."""

    def test_miss_count_increments_on_keyerror(self):
        """Test miss count increments on KeyError (L689, L716)."""
        cache = {}

        @cached(cache=cache, info=True)
        def func(x):
            return x
        func(1)
        info1 = func.cache_info()
        assert info1.misses == 1
        func(1)
        info2 = func.cache_info()
        assert info2.misses == 1
        assert info2.hits == 1
