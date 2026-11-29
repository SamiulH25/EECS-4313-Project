from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import cachetools.func
import functools

def test_lfu_cache_callable_maxsize_matches_lru():
    """lfu_cache with callable maxsize should have the same maxsize as lru_cache"""

    def f(x):
        return x * 2
    lfu = cachetools.func.lfu_cache(f)
    lru = functools.lru_cache(f)
    lfu(1)
    lru(1)
    assert lfu.cache_info().maxsize == lru.cache_info().maxsize, f'lfu maxsize {lfu.cache_info().maxsize} != lru maxsize {lru.cache_info().maxsize}'
    assert lfu.cache_info().maxsize == 128, f'lfu maxsize should be 128, got {lfu.cache_info().maxsize}'

def test_rr_cache_callable_maxsize_matches_lru():
    """rr_cache with callable maxsize should have the same maxsize as functools.lru_cache"""

    def f(x):
        return x * 2
    rr = cachetools.func.rr_cache(f)
    lru = functools.lru_cache(f)
    rr(1)
    lru(1)
    assert rr.cache_info().maxsize == lru.cache_info().maxsize, f'rr maxsize {rr.cache_info().maxsize} != lru maxsize {lru.cache_info().maxsize}'
    assert rr.cache_info().maxsize == 128, f'rr maxsize should be 128, got {rr.cache_info().maxsize}'
