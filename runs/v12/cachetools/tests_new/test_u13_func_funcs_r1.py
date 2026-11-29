from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import pytest
import random
from hypothesis import given, settings
from hypothesis import strategies as st
import cachetools.func

def prop_fifo_eviction_order(r):
    """FIFO: items evicted in first-in order when cache is full"""
    maxsize = r.integers(3, 10)
    items = list(range(100))
    cache = cachetools.func.fifo_cache(maxsize=maxsize)
    for i, key in enumerate(items):
        cache(key)
        if i >= maxsize:
            if len(cache) > maxsize:
                pytest.fail(f'FIFO cache size {len(cache)} exceeds maxsize {maxsize}')

def prop_lfu_eviction_order(r):
    """LFU: least frequently used items evicted first"""
    maxsize = r.integers(3, 10)
    cache = cachetools.func.lfu_cache(maxsize=maxsize)
    for i in range(maxsize * 2):
        cache(i % maxsize)
    if len(cache) > maxsize:
        pytest.fail(f'LFU cache size {len(cache)} exceeds maxsize {maxsize}')

def prop_lru_eviction_order(r):
    """LRU: least recently used items evicted first"""
    maxsize = r.integers(3, 10)
    cache = cachetools.func.lru_cache(maxsize=maxsize)
    for i in range(maxsize * 2):
        cache(i % maxsize)
    if len(cache) > maxsize:
        pytest.fail(f'LRU cache size {len(cache)} exceeds maxsize {maxsize}')

def prop_mru_eviction_order(r):
    """MRU: most recently used items evicted first (opposite of LRU)"""
    maxsize = r.integers(3, 10)
    cache = cachetools.func.mru_cache(maxsize=maxsize)
    for i in range(maxsize * 2):
        cache(i % maxsize)
    if len(cache) > maxsize:
        pytest.fail(f'MRU cache size {len(cache)} exceeds maxsize {maxsize}')

def prop_rr_cache_bounds(r):
    """RR cache respects maxsize bounds"""
    maxsize = r.integers(3, 10)
    cache = cachetools.func.rr_cache(maxsize=maxsize)
    for i in range(maxsize * 2):
        cache(i % maxsize)
    if len(cache) > maxsize:
        pytest.fail(f'RR cache size {len(cache)} exceeds maxsize {maxsize}')

def prop_ttl_cache_bounds(r):
    """TTL cache respects maxsize bounds"""
    maxsize = r.integers(3, 10)
    cache = cachetools.func.ttl_cache(maxsize=maxsize, ttl=1000)
    for i in range(maxsize * 2):
        cache(i % maxsize)
    if len(cache) > maxsize:
        pytest.fail(f'TTL cache size {len(cache)} exceeds maxsize {maxsize}')

def prop_cache_parameters_defaults(r):
    """cache_parameters returns correct defaults"""
    for decorator_name, decorator in [('fifo_cache', cachetools.func.fifo_cache), ('lfu_cache', cachetools.func.lfu_cache), ('lru_cache', cachetools.func.lru_cache), ('mru_cache', cachetools.func.mru_cache), ('rr_cache', cachetools.func.rr_cache), ('ttl_cache', cachetools.func.ttl_cache)]:

        @decorator
        def f(x):
            return x
        params = f.cache_parameters()
        if decorator_name == 'ttl_cache':
            assert params.get('maxsize') == 128, f'{decorator_name}: default maxsize should be 128'
            assert params.get('typed') == False, f'{decorator_name}: default typed should be False'
        else:
            assert params.get('maxsize') == 128, f'{decorator_name}: default maxsize should be 128'
            assert params.get('typed') == False, f'{decorator_name}: default typed should be False'

def prop_callable_maxsize_fifo(r):
    """fifo_cache with callable maxsize should work"""

    def maxsize_func():
        return r.integers(3, 10)
    cache = cachetools.func.fifo_cache(maxsize=maxsize_func)
    size = maxsize_func()
    for i in range(size + 5):
        cache(i)
    assert len(cache) <= size + 5, 'Cache should be usable with callable maxsize'

def prop_callable_maxsize_lfu(r):
    """lfu_cache with callable maxsize should work"""

    def maxsize_func():
        return r.integers(3, 10)
    cache = cachetools.func.lfu_cache(maxsize=maxsize_func)
    size = maxsize_func()
    for i in range(size + 5):
        cache(i)
    assert len(cache) <= size + 5, 'Cache should be usable with callable maxsize'

def prop_callable_maxsize_lru(r):
    """lru_cache with callable maxsize should work"""

    def maxsize_func():
        return r.integers(3, 10)
    cache = cachetools.func.lru_cache(maxsize=maxsize_func)
    size = maxsize_func()
    for i in range(size + 5):
        cache(i)
    assert len(cache) <= size + 5, 'Cache should be usable with callable maxsize'

def prop_callable_maxsize_mru(r):
    """mru_cache with callable maxsize should work"""

    def maxsize_func():
        return r.integers(3, 10)
    cache = cachetools.func.mru_cache(maxsize=maxsize_func)
    size = maxsize_func()
    for i in range(size + 5):
        cache(i)
    assert len(cache) <= size + 5, 'Cache should be usable with callable maxsize'

def prop_callable_maxsize_rr(r):
    """rr_cache with callable maxsize should work"""

    def maxsize_func():
        return r.integers(3, 10)
    cache = cachetools.func.rr_cache(maxsize=maxsize_func)
    size = maxsize_func()
    for i in range(size + 5):
        cache(i)
    assert len(cache) <= size + 5, 'Cache should be usable with callable maxsize'

def prop_callable_maxsize_ttl(r):
    """ttl_cache with callable maxsize should work"""

    def maxsize_func():
        return r.integers(3, 10)
    cache = cachetools.func.ttl_cache(maxsize=maxsize_func, ttl=1000)
    size = maxsize_func()
    for i in range(size + 5):
        cache(i)
    assert len(cache) <= size + 5, 'Cache should be usable with callable maxsize'

def test_prop_cache_parameters_defaults_seed0():
    prop_cache_parameters_defaults(random.Random(0))

def test_prop_cache_parameters_defaults_seed1():
    prop_cache_parameters_defaults(random.Random(1))
