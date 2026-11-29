from cachetools import *
from cachetools import cached, LRUCache

def test_misses_count_with_info_true():
    """Test that misses is counted correctly when info=True and cache=None"""

    @cached(cache=None, info=True)
    def f(x):
        return x * 2
    f(1)
    info = f.cache_info()
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'

def test_hits_misses_with_mapping_cache():
    """Test that hits/misses work with dict cache"""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x * 2
    f(1)
    info = f.cache_info()
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    f(1)
    info = f.cache_info()
    assert info.hits == 1, f'Expected hits=1, got {info.hits}'
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
