from cachetools import *
import time
from cachetools import TTLCache

def test_exact_expiry_getitem():
    """Test that __getitem__ correctly handles items expiring exactly now."""
    timer = [0]

    def timer_func():
        return timer[0]
    cache = TTLCache(maxsize=10, ttl=5, timer=timer_func)
    cache['key'] = 'value'
    assert cache['key'] == 'value'
    timer[0] = 5
    try:
        val = cache['key']
        assert False, f'Expected KeyError at exact expiry time, but got {val}'
    except KeyError:
        pass
if __name__ == '__main__':
    test_exact_expiry_contains()
    test_exact_expiry_iter()
    test_exact_expiry_expire()
    test_exact_expiry_getitem()
    test_post_expiry_contains()
    test_post_expiry_iter()
    print('All tests passed')
