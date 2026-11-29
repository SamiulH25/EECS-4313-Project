"""Test callable maxsize decorators."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import cachetools.func
import pytest

def test_lru_cache_callable_maxsize():
    """Test lru_cache with callable maxsize."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 2
    cache = cachetools.func.lru_cache(maxsize=dynamic_maxsize)(f)
    cache(1)
    cache(2)
    cache(3)
    info = cache.cache_info()
    assert info['currsize'] == 2, f'Expected currsize=2, got {info['currsize']}'

def test_fifo_cache_callable_maxsize():
    """Test fifo_cache with callable maxsize."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 2
    cache = cachetools.func.fifo_cache(maxsize=dynamic_maxsize)(f)
    cache(1)
    cache(2)
    cache(3)
    info = cache.cache_info()
    assert info['currsize'] == 2, f'Expected currsize=2, got {info['currsize']}'

def test_lfu_cache_callable_maxsize():
    """Test lfu_cache with callable maxsize."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 2
    cache = cachetools.func.lfu_cache(maxsize=dynamic_maxsize)(f)
    cache(1)
    cache(2)
    cache(3)
    info = cache.cache_info()
    assert info['currsize'] == 2, f'Expected currsize=2, got {info['currsize']}'

def test_mru_cache_callable_maxsize():
    """Test mru_cache with callable maxsize."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 2
    cache = cachetools.func.mru_cache(maxsize=dynamic_maxsize)(f)
    cache(1)
    cache(2)
    cache(3)
    info = cache.cache_info()
    assert info['currsize'] == 2, f'Expected currsize=2, got {info['currsize']}'

def test_rr_cache_callable_maxsize():
    """Test rr_cache with callable maxsize."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 2
    cache = cachetools.func.rr_cache(maxsize=dynamic_maxsize)(f)
    cache(1)
    cache(2)
    cache(3)
    info = cache.cache_info()
    assert info['currsize'] == 2, f'Expected currsize=2, got {info['currsize']}'

def test_ttl_cache_callable_maxsize():
    """Test ttl_cache with callable maxsize."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 2
    cache = cachetools.func.ttl_cache(maxsize=dynamic_maxsize, ttl=600)(f)
    cache(1)
    cache(2)
    cache(3)
    info = cache.cache_info()
    assert info['currsize'] == 2, f'Expected currsize=2, got {info['currsize']}'

def test_callable_maxsize_returns_different_values():
    """Test that callable maxsize returns different values."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 10 if call_count[0] == 1 else 5
    cache = cachetools.func.lru_cache(maxsize=dynamic_maxsize)(f)
    cache(1)
    cache(2)
    cache(3)
    cache(4)
    cache(5)
    cache(6)
    cache(7)
    cache(8)
    cache(9)
    cache(10)
    info = cache.cache_info()
    assert info['currsize'] == 10, f'Expected currsize=10, got {info['currsize']}'
    cache(11)
    info = cache.cache_info()
    assert info['currsize'] == 5, f'Expected currsize=5, got {info['currsize']}'
