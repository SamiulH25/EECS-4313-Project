from cachetools import *
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_callable_maxsize():
    """Test that fifo_cache with callable maxsize uses correct internal size."""

    @fifo_cache
    def f():
        return 1
    assert f.cache_parameters()['maxsize'] == 128

def test_lru_cache_callable_maxsize():
    """Test that lru_cache with callable maxsize uses correct internal size."""

    @lru_cache
    def f():
        return 1
    assert f.cache_parameters()['maxsize'] == 128

def test_mru_cache_callable_maxsize():
    """Test that mru_cache with callable maxsize uses correct internal size."""

    @mru_cache
    def f():
        return 1
    assert f.cache_parameters()['maxsize'] == 128

def test_ttl_cache_callable_maxsize():
    """Test that ttl_cache with callable maxsize uses correct internal size."""

    @ttl_cache
    def f():
        return 1
    assert f.cache_parameters()['maxsize'] == 128
