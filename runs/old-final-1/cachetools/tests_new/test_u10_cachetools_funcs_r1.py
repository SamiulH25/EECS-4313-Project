"""Tests for cachetools.cached decorator - exposing bugs at risk points."""
from cachetools import *
import pytest
from cachetools import cached, LRUCache, keys
from collections import OrderedDict

def reference_cached(cache=None, key=keys.hashkey, lock=None, info=False):
    """Reference implementation without bugs."""
    if info:
        hits = misses = 0

        def getinfo():
            nonlocal hits, misses
            if isinstance(cache, LRUCache):
                return type('CacheInfo', (), {'hits': hits, 'misses': misses, 'maxsize': cache.maxsize, 'currsize': cache.currsize})()
            elif isinstance(cache, dict):
                return type('CacheInfo', (), {'hits': hits, 'misses': misses, 'maxsize': None, 'currsize': len(cache)})()
            else:
                return type('CacheInfo', (), {'hits': hits, 'misses': misses, 'maxsize': 0, 'currsize': 0})()

        def wrapper(*args, **kwargs):
            nonlocal hits, misses
            k = key(*args, **kwargs)
            try:
                result = cache[k]
                hits += 1
                return result
            except KeyError:
                misses += 1
            v = func(*args, **kwargs)
            try:
                cache[k] = v
            except ValueError:
                pass
            return v

        def cache_clear():
            nonlocal hits, misses
            if cache is not None:
                cache.clear()
            hits = misses = 0
        wrapper.cache = cache
        wrapper.cache_key = key
        wrapper.cache_lock = lock
        wrapper.cache_info = getinfo
        wrapper.cache_clear = cache_clear
        return wrapper

def _make_cache_info(obj):
    """Extract CacheInfo fields from object."""
    return (obj.hits, obj.misses, obj.maxsize, obj.currsize)

class TestCachedHitsOnHit:
    """Test that hits are properly counted on cache hits."""

    def test_hits_increment_on_cache_hit_with_dict(self):
        """Test that hits increment on repeated calls with a dict."""
        cache = {}

        @cached(cache=cache, info=True)
        def func(x):
            return x * 2
        func(1)
        func(1)
        info = func.cache_info()
        assert info.hits == 1
        assert info.misses == 1

class TestCachedNoCache:
    """Test behavior when cache=None."""

    def test_no_cache_cache_clear_resets_counters(self):
        """Test that cache_clear resets counters when cache=None."""

        @cached(cache=None, info=True)
        def func(x):
            return x * 2
        func(1)
        info_before = func.cache_info()
        assert info_before.misses > 0
        func.cache_clear()
        info_after = func.cache_info()
        assert info_after.hits == 0
        assert info_after.misses == 0

class TestCachedBoundaryValues:
    """Test boundary values for cache operations."""

    def test_single_item_cache(self):
        """Test with single item cache."""
        cache = LRUCache(maxsize=1)

        @cached(cache=cache, info=True)
        def func(x):
            return x * 2
        func(1)
        info = func.cache_info()
        assert info.misses == 1
        assert info.hits == 0
        func(1)
        info = func.cache_info()
        assert info.hits == 1
        assert info.misses == 1
