from cachetools import cached
from cachetools import *
import pytest
from cachetools import LRUCache, cached as cached_decorator, keys

class TestCachedHitCountIncrement:
    """Tests verifying exact hit count increments."""

    def test_consecutive_hits_increment_by_one_each(self):
        """Each subsequent hit should increment hits counter by exactly 1."""
        cache = {}

        @cached(cache=cache, key=lambda *args: args[0], info=True)
        def f(x):
            return x * 2
        f(1)
        f(1)
        f(1)
        f(1)
        info = f.cache_info()
        assert info.hits == 3

    def test_different_keys_have_separate_counts(self):
        """Different cache keys should have separate hit/miss counts."""
        cache = {}

        @cached(cache=cache, key=lambda *args: args[0], info=True)
        def f(x):
            return x * 2
        f(1)
        f(2)
        f(1)
        f(2)
        info = f.cache_info()
        assert info.hits == 2
        assert info.misses == 2
