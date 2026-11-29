from cachetools import cached
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import LRUCache, cached, TTLCache

def reference_cached(cache, key_fn=None):
    """Reference implementation with proper hit/miss counting."""
    if key_fn is None:
        key_fn = lambda *args, **kwargs: (args, kwargs)
    hits = 0
    misses = 0

    def wrapper(*args, **kwargs):
        nonlocal hits, misses
        k = key_fn(*args, **kwargs)
        try:
            result = cache[k]
            hits += 1
            return result
        except KeyError:
            misses += 1
        v = func_wrapper(*args, **kwargs)
        cache[k] = v
        return v
    return (hits, misses)

def test_cache_miss_count_with_info_flag():
    """Test miss counting behavior with info flag."""

    @cached(cache=None, info=True)
    def compute(x):
        return x * x
    for i in range(5):
        compute(i)
    info = compute.cache_info()
    assert info.misses == 5, f'Expected 5 misses but got {info.misses}'
