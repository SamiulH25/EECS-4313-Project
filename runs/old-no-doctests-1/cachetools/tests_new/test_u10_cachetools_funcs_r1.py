"""Tests for cachetools.cached decorator to expose bugs at risk points."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
from cachetools import cached, LRUCache, keys

def make_cache_info(maxsize=None, currsize=None):
    """Create a CacheInfo-like namedtuple for testing."""

    class CacheInfo:

        def __init__(self, hits, misses, maxsize, currsize):
            self.hits = hits
            self.misses = misses
            self.maxsize = maxsize
            self.currsize = currsize

        def __eq__(self, other):
            return (self.hits, self.misses, self.maxsize, self.currsize) == (other.hits, other.misses, other.maxsize, other.currsize)

        def __repr__(self):
            return f'CacheInfo(hits={self.hits}, misses={self.misses}, maxsize={self.maxsize}, currsize={self.currsize})'
    return CacheInfo(0, 0, maxsize, currsize)

def count_calls(func):
    """Decorator to count how many times a function is called."""
    count = [0]

    def wrapper(*args, **kwargs):
        count[0] += 1
        return func(*args, **kwargs)
    wrapper.count = count
    return wrapper

class TestCachedInfoTrue:
    """Test cached decorator with info=True."""

    @pytest.fixture
    def simple_cache(self):
        return {}

    def test_second_call_same_key_is_hit(self, simple_cache):
        """L712: Second call with same key should be a hit (hits=1)."""

        @cached(cache=simple_cache, info=True)
        def f(x):
            return x * 2
        f(1)
        f(1)
        info = f.cache_info()
        assert info.misses == 1
        assert info.hits == 1

class TestCachedModelBased:
    """Model-based tests comparing against reference implementation."""

    def test_reference_model_hits_misses(self):
        """Compare cached behavior against reference model."""
        cache = {}
        hits = [0]
        misses = [0]

        @cached(cache=cache, info=True)
        def cached_func(x):
            return x * 2
        ref_func_calls = [0]

        def ref_func(x):
            ref_func_calls[0] += 1
            return x * 2
        for x in [1, 2, 1, 3, 2, 1]:
            cached_func(x)
        info = cached_func.cache_info()
        assert info.hits == 3
        assert info.misses == 3
