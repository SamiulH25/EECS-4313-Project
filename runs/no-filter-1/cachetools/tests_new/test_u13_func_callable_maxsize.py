"""Test callable maxsize in func decorators."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import cachetools.func
import pytest

def test_fifo_cache_callable_maxsize():
    """Test fifo_cache with callable maxsize."""

    def get_maxsize():
        return 100

    def f(x):
        return x * 2
    cache = cachetools.func.fifo_cache(get_maxsize)(f)
    result1 = cache(1)
    result2 = cache(2)
    assert result1 == 2
    assert result2 == 4
    info = cache.cache_parameters()
    assert info['maxsize'] == 100
    assert info['typed'] == False

def test_lfu_cache_callable_maxsize():
    """Test lfu_cache with callable maxsize."""

    def get_maxsize():
        return 100

    def f(x):
        return x * 2
    cache = cachetools.func.lfu_cache(get_maxsize)(f)
    result1 = cache(1)
    result2 = cache(2)
    assert result1 == 2
    assert result2 == 4
    info = cache.cache_parameters()
    assert info['maxsize'] == 100
    assert info['typed'] == False

def test_lru_cache_callable_maxsize():
    """Test lru_cache with callable maxsize."""

    def get_maxsize():
        return 100

    def f(x):
        return x * 2
    cache = cachetools.func.lru_cache(get_maxsize)(f)
    result1 = cache(1)
    result2 = cache(2)
    assert result1 == 2
    assert result2 == 4
    info = cache.cache_parameters()
    assert info['maxsize'] == 100
    assert info['typed'] == False

def test_mru_cache_callable_maxsize():
    """Test mru_cache with callable maxsize."""

    def get_maxsize():
        return 100

    def f(x):
        return x * 2
    cache = cachetools.func.mru_cache(get_maxsize)(f)
    result1 = cache(1)
    result2 = cache(2)
    assert result1 == 2
    assert result2 == 4
    info = cache.cache_parameters()
    assert info['maxsize'] == 100
    assert info['typed'] == False

def test_rr_cache_callable_maxsize():
    """Test rr_cache with callable maxsize."""

    def get_maxsize():
        return 100

    def f(x):
        return x * 2
    cache = cachetools.func.rr_cache(get_maxsize)(f)
    result1 = cache(1)
    result2 = cache(2)
    assert result1 == 2
    assert result2 == 4
    info = cache.cache_parameters()
    assert info['maxsize'] == 100
    assert info['typed'] == False

def test_ttl_cache_callable_maxsize():
    """Test ttl_cache with callable maxsize."""
    import time

    def get_maxsize():
        return 100

    def f(x):
        return x * 2
    cache = cachetools.func.ttl_cache(get_maxsize, ttl=600)(f)
    result1 = cache(1)
    result2 = cache(2)
    assert result1 == 2
    assert result2 == 4
    info = cache.cache_parameters()
    assert info['maxsize'] == 100
    assert info['typed'] == False

def test_callable_maxsize_returns_different_values():
    """Test that callable maxsize can return different values."""

    def f(x):
        return x * 2
    call_count = [0]

    def dynamic_maxsize():
        call_count[0] += 1
        return 50 + call_count[0]
    cache = cachetools.func.lru_cache(dynamic_maxsize)(f)
    result1 = cache(1)
    assert result1 == 2
    info = cache.cache_parameters()
    assert info['maxsize'] == 51
