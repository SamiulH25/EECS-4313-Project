from cachetools import *
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_callable_maxsize_size():
    """Test FIFO cache with callable maxsize uses correct size (128, not 127)."""

    def f(x):
        return x * 2
    decorator = fifo_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    result = wrapped(128)
    assert result == 128 * 2, f'Expected 256 but got {result}. Cache size is 127, not 128.'

def test_lfu_cache_callable_maxsize_size():
    """Test LFU cache with callable maxsize uses correct size (127, not 128)."""

    def f(x):
        return x * 3
    decorator = lfu_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(127):
        wrapped(i)
    result = wrapped(127)
    assert result == 127 * 3, f'Expected 381 but got {result}. Cache size is 128, not 127.'

def test_lru_cache_callable_maxsize_size():
    """Test LRU cache with callable maxsize uses correct size (128, not 129)."""

    def f(x):
        return x * 4
    decorator = lru_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    result = wrapped(128)
    assert result == 128 * 4, f'Expected 512 but got {result}. Cache size is 129, not 128.'

def test_mru_cache_callable_maxsize_size():
    """Test MRU cache with callable maxsize uses correct size (128, not 127)."""

    def f(x):
        return x * 5
    decorator = mru_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    result = wrapped(128)
    assert result == 128 * 5, f'Expected 640 but got {result}. Cache size is 127, not 128.'

def test_rr_cache_callable_maxsize_size():
    """Test RR cache with callable maxsize uses correct size (129, not 128)."""

    def f(x):
        return x * 6
    decorator = rr_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(129):
        wrapped(i)
    result = wrapped(129)
    assert result == 129 * 6, f'Expected 774 but got {result}. Cache size is 128, not 129.'

def test_ttl_cache_callable_maxsize_size():
    """Test TTL cache with callable maxsize uses correct size (128, not 127)."""

    def f(x):
        return x * 7
    decorator = ttl_cache(maxsize=lambda: 10)
    wrapped = decorator(f)
    for i in range(128):
        wrapped(i)
    result = wrapped(128)
    assert result == 128 * 7, f'Expected 896 but got {result}. Cache size is 127, not 128.'
