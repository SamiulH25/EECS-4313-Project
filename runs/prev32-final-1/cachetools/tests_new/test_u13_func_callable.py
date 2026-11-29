"""Test that callable maxsize returns correct cache info."""
from cachetools import *
import pytest
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_callable_maxsize():
    """FIFO cache with callable maxsize should report correct maxsize."""

    def my_maxsize():
        return 100
    cached_func = fifo_cache(my_maxsize)
    params = cached_func.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_lru_cache_callable_maxsize():
    """LRU cache with callable maxsize should report correct maxsize."""

    def my_maxsize():
        return 100
    cached_func = lru_cache(my_maxsize)
    params = cached_func.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_mru_cache_callable_maxsize():
    """MRU cache with callable maxsize should report correct maxsize."""

    def my_maxsize():
        return 100
    cached_func = mru_cache(my_maxsize)
    params = cached_func.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_ttl_cache_callable_maxsize():
    """TTL cache with callable maxsize should report correct maxsize."""

    def my_maxsize():
        return 100
    cached_func = ttl_cache(my_maxsize)
    params = cached_func.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'
