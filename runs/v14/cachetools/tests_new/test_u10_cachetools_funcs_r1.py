from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import cached, LRUCache, keys

class TestCachedHitMissCounting:
    """Test hit/miss counting correctness"""

    def test_hit_miss_counting_basic(self):
        """Test basic hit/miss counting"""

        @cached(cache={}, info=True)
        def func(x):
            return x * 2
        func(1)
        info = func.cache_info()
        assert info.misses == 1
        assert info.hits == 0
        func(1)
        info = func.cache_info()
        assert info.misses == 1
        assert info.hits == 1
        func(2)
        info = func.cache_info()
        assert info.misses == 2
        assert info.hits == 1

    def test_hit_miss_counting_many_calls(self):
        """Test hit/miss counting with many calls"""

        @cached(cache={}, info=True)
        def func(x):
            return x * 2
        for _ in range(10):
            func(1)
        info = func.cache_info()
        assert info.misses == 1
        assert info.hits == 9
