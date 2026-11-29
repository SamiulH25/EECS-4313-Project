from cachetools import *
from cachetools import cached

def test_cache_none_info_misses():
    """Test that misses are counted correctly when cache=None and info=True"""

    @cached(cache=None, info=True)
    def f(x):
        return x * 2
    result = f(1)
    info = f.cache_info()
    assert info.misses == 1, f'Expected misses=1, got {info.misses}'
    result = f(2)
    info = f.cache_info()
    assert info.misses == 2, f'Expected misses=2, got {info.misses}'
    result = f(3)
    info = f.cache_info()
    assert info.misses == 3, f'Expected misses=3, got {info.misses}'
if __name__ == '__main__':
    test_cache_none_info_misses()
