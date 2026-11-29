from cachetools import *
from cachetools import cached, LRUCache

def test_hit_count_with_lock_none():
    """Test that hit count is properly incremented when lock=None."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, lock=None, info=True)
    def f(x):
        return x * 2
    result1 = f(1)
    info1 = f.cache_info()
    assert info1.hits == 0, f'Expected 0 hits after first call, got {info1.hits}'
    assert info1.misses == 1, f'Expected 1 miss after first call, got {info1.misses}'
    result2 = f(1)
    info2 = f.cache_info()
    assert info2.hits == 1, f'Expected 1 hit after second call, got {info2.hits}'
    assert info2.misses == 1, f'Expected 1 miss after second call, got {info2.misses}'
    result3 = f(1)
    info3 = f.cache_info()
    assert info3.hits == 2, f'Expected 2 hits after third call, got {info3.hits}'
    assert info3.misses == 1, f'Expected 1 miss after third call, got {info3.misses}'
    result4 = f(2)
    info4 = f.cache_info()
    assert info4.hits == 2, f'Expected 2 hits after fourth call, got {info4.hits}'
    assert info4.misses == 2, f'Expected 2 misses after fourth call, got {info4.misses}'
if __name__ == '__main__':
    test_hit_count_with_lock_none()
    test_miss_count_with_lock_none()
    test_hit_count_with_lock()
    test_cache_clear_hits_misses()
    print('All tests passed!')
