"""Test that callable maxsize decorators report correct cache size."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import cachetools.func as func

def test_fifo_cache_callable_maxsize():
    """FIFO cache with callable maxsize should report correct size."""

    def f():
        return 1
    wrapped = func.fifo_cache(callable(f))(f)
    params = wrapped.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_lfu_cache_callable_maxsize():
    """LFU cache with callable maxsize should report correct size."""

    def f():
        return 1
    wrapped = func.lfu_cache(callable(f))(f)
    params = wrapped.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_lru_cache_callable_maxsize():
    """LRU cache with callable maxsize should report correct size."""

    def f():
        return 1
    wrapped = func.lru_cache(callable(f))(f)
    params = wrapped.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_mru_cache_callable_maxsize():
    """MRU cache with callable maxsize should report correct size."""

    def f():
        return 1
    wrapped = func.mru_cache(callable(f))(f)
    params = wrapped.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_rr_cache_callable_maxsize():
    """RR cache with callable maxsize should report correct size."""

    def f():
        return 1
    wrapped = func.rr_cache(callable(f))(f)
    params = wrapped.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'

def test_ttl_cache_callable_maxsize():
    """TTL cache with callable maxsize should report correct size."""

    def f():
        return 1
    wrapped = func.ttl_cache(callable(f))(f)
    params = wrapped.cache_parameters()
    assert params['maxsize'] == 128, f'Expected 128, got {params['maxsize']}'
