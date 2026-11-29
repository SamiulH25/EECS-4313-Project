"""Tests for cachetools.cached decorator focusing on risk points."""
from cachetools import *
import pytest
from cachetools import cached, LRUCache, keys
from collections import OrderedDict

class TestHitMissCounting:
    """Test hit/miss counter behavior at risk points."""

    def test_hit_counter_increments_on_cached_value(self):
        """Test that hits are counted when value is found in cache."""
        cache = LRUCache(maxsize=10)

        @cached(cache=cache, info=True)
        def func(x):
            return x * 2
        func(1)
        func(1)
        info = func.cache_info()
        assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
        assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

    def test_miss_counter_increments_on_new_key(self):
        """Test that misses are counted when value is not in cache."""
        cache = LRUCache(maxsize=10)

        @cached(cache=cache, info=True)
        def func(x):
            return x * 2
        func(1)
        func(2)
        func(1)
        info = func.cache_info()
        assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
        assert info.misses == 2, f'Expected 2 misses, got {info.misses}'
