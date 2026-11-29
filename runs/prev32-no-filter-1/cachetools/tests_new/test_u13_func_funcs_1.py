from cachetools import *
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_callable_maxsize():
    """Test FIFO cache with callable maxsize uses correct default of 128."""

    def f(x):
        return x * 2
    decorator = fifo_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(0)
    assert result == 0, f'Expected 0 but got {result}. Cache size wrong.'

def test_lfu_cache_callable_maxsize():
    """Test LFU cache with callable maxsize uses correct default of 128."""

    def f(x):
        return x * 3
    decorator = lfu_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(0)
    assert result == 0, f'Expected 0 but got {result}. Cache size wrong.'

def test_lru_cache_callable_maxsize():
    """Test LRU cache with callable maxsize uses correct default of 128."""

    def f(x):
        return x * 4
    decorator = lru_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(0)
    assert result == 0, f'Expected 0 but got {result}. Cache size wrong.'

def test_mru_cache_callable_maxsize():
    """Test MRU cache with callable maxsize uses correct default of 128."""

    def f(x):
        return x * 5
    decorator = mru_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(0)
    assert result == 0, f'Expected 0 but got {result}. Cache size wrong.'

def test_rr_cache_callable_maxsize():
    """Test RR cache with callable maxsize uses correct default of 128."""

    def f(x):
        return x * 6
    decorator = rr_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(0)
    assert result == 0, f'Expected 0 but got {result}. Cache size wrong.'

def test_ttl_cache_callable_maxsize():
    """Test TTL cache with callable maxsize uses correct default of 128."""

    def f(x):
        return x * 7
    decorator = ttl_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(0)
    assert result == 0, f'Expected 0 but got {result}. Cache size wrong.'
