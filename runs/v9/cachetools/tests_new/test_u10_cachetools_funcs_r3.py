from cachetools import cached
from cachetools import *
import pytest
from cachetools import LRUCache, cached as cached_decorator, keys

class TestLRUCacheWithInfo:
    """Tests for LRU cache with info tracking."""

    def test_lru_cache_hits_and_misses_counted_correctly(self):
        cache = LRUCache(maxsize=2)

        @cached(cache, info=True)
        def f(x):
            return x * 2
        f(1)
        f(2)
        f(1)
        f(3)
        info = f.cache_info()
        assert info.hits == 1
        assert info.misses == 3
        assert info.currsize == 2

class TestHitMissCountingAccuracy:
    """Tests for accurate hit/miss counting."""

    def test_subsequent_same_arg_is_hit(self):
        cache = {}

        @cached(cache, info=True)
        def f(x):
            return x * 2
        f(1)
        f(1)
        info = f.cache_info()
        assert info.misses == 1
        assert info.hits == 1

    def test_mixed_calls_count_correctly(self):
        cache = {}

        @cached(cache, info=True)
        def f(x):
            return x * 2
        f(1)
        f(2)
        f(1)
        f(3)
        f(2)
        f(4)
        info = f.cache_info()
        assert info.misses == 4
        assert info.hits == 2
