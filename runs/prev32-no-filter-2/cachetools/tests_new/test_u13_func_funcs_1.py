from cachetools import *
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_callable_maxsize():
    """Test FIFO cache decorator with callable maxsize."""

    @fifo_cache(maxsize=lambda: 10)
    def f(x):
        return x * 2
    assert f(1) == 2
    assert f(1) == 2

def test_lfu_cache_callable_maxsize():
    """Test LFU cache decorator with callable maxsize."""

    @lfu_cache(maxsize=lambda: 10)
    def f(x):
        return x * 2
    assert f(1) == 2
    assert f(1) == 2

def test_lru_cache_callable_maxsize():
    """Test LRU cache decorator with callable maxsize."""

    @lru_cache(maxsize=lambda: 10)
    def f(x):
        return x * 2
    assert f(1) == 2
    assert f(1) == 2

def test_mru_cache_callable_maxsize():
    """Test MRU cache decorator with callable maxsize."""

    @mru_cache(maxsize=lambda: 10)
    def f(x):
        return x * 2
    assert f(1) == 2
    assert f(1) == 2

def test_rr_cache_callable_maxsize():
    """Test RR cache decorator with callable maxsize."""

    @rr_cache(maxsize=lambda: 10)
    def f(x):
        return x * 2
    assert f(1) == 2
    assert f(1) == 2

def test_ttl_cache_callable_maxsize():
    """Test TTL cache decorator with callable maxsize."""

    @ttl_cache(maxsize=lambda: 10)
    def f(x):
        return x * 2
    assert f(1) == 2
    assert f(1) == 2
