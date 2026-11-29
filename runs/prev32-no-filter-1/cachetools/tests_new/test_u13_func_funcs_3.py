from cachetools import *
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_callable_maxsize_eviction():
    """Test FIFO cache with callable maxsize evicts correctly (128 items, not 127)."""

    def f(x):
        return x * 2
    decorator = fifo_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    for i in range(128):
        result = wrapped(i)
        assert result == i * 2, f'Expected {i * 2} but got {result}. Cache size is 127, not 128.'

def test_lfu_cache_callable_maxsize_eviction():
    """Test LFU cache with callable maxsize evicts correctly (127 items, not 128)."""

    def f(x):
        return x * 3
    decorator = lfu_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(127):
        wrapped(i)
    for i in range(127):
        result = wrapped(i)
        assert result == i * 3, f'Expected {i * 3} but got {result}. Cache size is 128, not 127.'

def test_lru_cache_callable_maxsize_eviction():
    """Test LRU cache with callable maxsize evicts correctly (128 items, not 129)."""

    def f(x):
        return x * 4
    decorator = lru_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    for i in range(128):
        result = wrapped(i)
        assert result == i * 4, f'Expected {i * 4} but got {result}. Cache size is 129, not 128.'

def test_mru_cache_callable_maxsize_eviction():
    """Test MRU cache with callable maxsize evicts correctly (128 items, not 127)."""

    def f(x):
        return x * 5
    decorator = mru_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    for i in range(128):
        result = wrapped(i)
        assert result == i * 5, f'Expected {i * 5} but got {result}. Cache size is 127, not 128.'

def test_rr_cache_callable_maxsize_eviction():
    """Test RR cache with callable maxsize evicts correctly (129 items, not 128)."""

    def f(x):
        return x * 6
    decorator = rr_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    for i in range(129):
        result = wrapped(i)
        assert result == i * 6, f'Expected {i * 6} but got {result}. Cache size is 128, not 129.'

def test_ttl_cache_callable_maxsize_eviction():
    """Test TTL cache with callable maxsize evicts correctly (128 items, not 127)."""

    def f(x):
        return x * 7
    decorator = ttl_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    for i in range(128):
        result = wrapped(i)
        assert result == i * 7, f'Expected {i * 7} but got {result}. Cache size is 127, not 128.'
