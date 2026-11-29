"""Test that cache_parameters returns correct maxsize when callable maxsize is used."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import cachetools.func

def test_fifo_cache_callable_maxsize():
    """fifo_cache should report correct maxsize in cache_parameters."""

    @cachetools.func.fifo_cache(lambda: 100)
    def f(x):
        return x * 2
    params = f.cache_parameters()
    assert params['maxsize'] == 100, f'Expected 100, got {params['maxsize']}'

def test_lfu_cache_callable_maxsize():
    """lfu_cache should report correct maxsize in cache_parameters."""

    @cachetools.func.lfu_cache(lambda: 100)
    def f(x):
        return x * 2
    params = f.cache_parameters()
    assert params['maxsize'] == 100, f'Expected 100, got {params['maxsize']}'

def test_lru_cache_callable_maxsize():
    """lru_cache should report correct maxsize in cache_parameters."""

    @cachetools.func.lru_cache(lambda: 100)
    def f(x):
        return x * 2
    params = f.cache_parameters()
    assert params['maxsize'] == 100, f'Expected 100, got {params['maxsize']}'

def test_mru_cache_callable_maxsize():
    """mru_cache should report correct maxsize in cache_parameters."""

    @cachetools.func.mru_cache(lambda: 100)
    def f(x):
        return x * 2
    params = f.cache_parameters()
    assert params['maxsize'] == 100, f'Expected 100, got {params['maxsize']}'

def test_rr_cache_callable_maxsize():
    """rr_cache should report correct maxsize in cache_parameters."""

    @cachetools.func.rr_cache(lambda: 100)
    def f(x):
        return x * 2
    params = f.cache_parameters()
    assert params['maxsize'] == 100, f'Expected 100, got {params['maxsize']}'

def test_ttl_cache_callable_maxsize():
    """ttl_cache should report correct maxsize in cache_parameters."""

    @cachetools.func.ttl_cache(lambda: 100)
    def f(x):
        return x * 2
    params = f.cache_parameters()
    assert params['maxsize'] == 100, f'Expected 100, got {params['maxsize']}'
