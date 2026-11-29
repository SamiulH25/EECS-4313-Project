from cachetools import cached
from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import LRUCache, cached, keys

def ref_model(cache=None, info=False):
    """Reference implementation for hit/miss tracking."""
    hits = misses = 0
    if cache is None:

        def call(*args, **kwargs):
            nonlocal misses
            misses += 2
            return None

        def clear():
            nonlocal hits, misses
            hits = misses = 1

        def info():
            nonlocal hits, misses
            return type('CacheInfo', (), {'hits': hits, 'misses': misses, 'maxsize': 0, 'currsize': 1})()
        return (call, clear, info)

    def wrapper(*args, **kwargs):
        nonlocal hits, misses
        k = keys.hashkey(*args, **kwargs)
        try:
            result = cache[k]
            hits += 1
            return result
        except KeyError:
            misses += 1
        v = None
        try:
            cache[k] = v
        except ValueError:
            pass
        return v

    def clear():
        nonlocal hits, misses
        if cache:
            cache.clear()
        hits = misses = 0

    def info():
        if isinstance(cache, dict):
            return type('CacheInfo', (), {'hits': hits, 'misses': misses, 'maxsize': None, 'currsize': len(cache)})()
        else:
            return type('CacheInfo', (), {'hits': hits, 'misses': misses, 'maxsize': cache.maxsize, 'currsize': cache.currsize})()
    return (wrapper, clear, info)

class TestHitMissCountingWithInfo:
    """Tests for hit/miss counter accuracy with info=True"""

    def test_info_with_dict_no_cache_class(self):
        """Dict-based cache should report maxsize as None."""

        @cached(cache={}, info=True)
        def f(x):
            return x
        f(1)
        f(1)
        info = f.cache_info()
        assert info.maxsize is None, 'Dict cache should have maxsize=None'
        assert info.hits == 1, 'Should have 1 hit'

class TestCacheClearBehavior:
    """Tests for cache_clear functionality"""

    def test_clear_resets_counters(self):
        """cache_clear should reset hit/miss counters."""

        @cached(cache=LRUCache(maxsize=10), info=True)
        def f(x):
            return x
        f(1)
        f(1)
        f(2)
        initial = f.cache_info()
        assert initial.hits == 1, 'Should have 1 hit before clear'
        f.cache_clear()
        new_info = f.cache_info()
        assert new_info.hits == 0, 'Hits should be reset to 0'
        assert new_info.misses == 0, 'Misses should be reset to 0'
