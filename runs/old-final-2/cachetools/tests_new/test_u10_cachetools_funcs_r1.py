from cachetools import cached
from cachetools import *
import pytest
from cachetools import LRUCache, cached, keys
from hypothesis import given, strategies as st
import threading
import collections

class TestCachedDecorator:
    """Tests for the cached decorator at various risk points."""

    def test_lru_cache_info_hits_misses(self):
        """Test hits/misses counting with LRUCache (L646, L686, L712)."""
        cache = LRUCache(maxsize=10)

        @cached(cache=cache, info=True)
        def func(x):
            return x * 2
        assert func(1) == 2
        info = func.cache_info()
        assert info.hits == 0
        assert info.misses == 1
        assert func(1) == 2
        info = func.cache_info()
        assert info.hits == 1
        assert info.misses == 1
        assert func(2) == 4
        info = func.cache_info()
        assert info.hits == 1
        assert info.misses == 2

    def test_plain_dict_info_hits_misses(self):
        """Test cache info with plain dict (L654-L658, L664)."""
        cache = {}

        @cached(cache=cache, info=True)
        def func(x):
            return x * 2
        assert func(1) == 2
        info = func.cache_info()
        assert info.hits == 0
        assert info.misses == 1
        assert info.maxsize is None
        assert info.currsize == 1
        assert func(1) == 2
        info = func.cache_info()
        assert info.hits == 1
        assert info.misses == 1
        assert info.currsize == 1

    def test_cache_none_info(self):
        """Test with cache=None (L666, L667-L677)."""

        @cached(cache=None, info=True)
        def func(x):
            return x * 2
        assert func(1) == 2
        info = func.cache_info()
        assert info.hits == 0
        assert info.misses == 1
        assert info.maxsize == 0
        assert info.currsize == 1
        assert func(1) == 2
        info = func.cache_info()
        assert info.hits == 0
        assert info.misses == 2

    def test_cache_clear_none_info(self):
        """Test cache_clear with cache=None (L675)."""

        @cached(cache=None, info=True)
        def func(x):
            return x * 2
        func(1)
        func(1)
        info = func.cache_info()
        assert info.misses == 2
        func.cache_clear()
        info = func.cache_info()
        assert info.hits == 0
        assert info.misses == 0

class TestCachedReference:
    """Differential tests comparing cached to reference implementation."""

    def test_matches_reference_cache_none(self):
        """Test cached decorator matches reference with cache=None."""

        @cached(cache=None, info=True)
        def func(x):
            return x * 2
        ref_misses = [0]

        @cached(cache=None, info=False)
        def ref_func(x):
            ref_misses[0] += 1
            return x * 2
        for x in [-1, 0, 1, 100, -100]:
            result = func(x)
            ref_result = ref_func(x)
            assert result == ref_result, f'Result mismatch for {x}: {result} vs {ref_result}'
            info = func.cache_info()
            assert info.hits == 0, f'Hit should be 0 for None cache: {info.hits}'
            assert info.misses == ref_misses[0], f'Miss mismatch for {x}: {info.misses} vs {ref_misses[0]}'

class TestCachedBoundary:
    """Boundary and edge case tests."""

    def test_cache_clear_none_info(self):
        """Test cache_clear with cache=None, info=True (L675)."""

        @cached(cache=None, info=True)
        def func(x):
            return x * 2
        func(1)
        func(2)
        func.cache_clear()
        info = func.cache_info()
        assert info.hits == 0
        assert info.misses == 0
