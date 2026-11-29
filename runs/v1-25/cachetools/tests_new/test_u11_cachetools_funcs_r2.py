"""Tests for cachedmethod decorator focusing on risk points."""
import pytest
from cachetools import LRUCache, cachedmethod, keys

class TestCacheNoneHandling:
    """Test behavior when cache returns None (edge case)."""

    class Cached:

        def __init__(self):
            self.call_count = 0

        @cachedmethod(lambda self: None)
        def get(self, value):
            self.call_count += 1
            return f'value_{value}'

    def test_none_cache_returns_method_result(self):
        obj = self.Cached()
        assert obj.get(1) == 'value_1'
        assert obj.get(1) == 'value_1'
        assert obj.call_count == 1

class TestMultipleArguments:
    """Test caching with multiple arguments."""

    class MultiArg:

        def __init__(self):
            self.cache = LRUCache(maxsize=10)
            self.results = {}

        @cachedmethod(lambda self: self.cache)
        def compute(self, x, y, z):
            key = (x, y, z)
            if key not in self.results:
                self.results[key] = x + y + z
            return self.results[key]

    def test_multi_arg_different_combinations(self):
        obj = self.MultiArg()
        r1 = obj.compute(1, 2, 3)
        r2 = obj.compute(3, 2, 1)
        r3 = obj.compute(1, 3, 2)
        assert r1 == 6
        assert r2 == 6
        assert r3 == 6
        assert obj.results[1, 2, 3] is not obj.results[3, 2, 1]
