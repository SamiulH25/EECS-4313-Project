from cachetools import *
from cachetools import TLRUCache

def test_contains_vs_getitem_boundary():
    """Test that __contains__ and __getitem__ behave consistently at the boundary."""

    class FixedTimer:

        def __init__(self, value):
            self.value = value

        def __call__(self):
            return self.value

        def __enter__(self):
            return self.value

        def __exit__(self, *args):
            pass
    timer = FixedTimer(100)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache['key'] = 'value'
    timer.value = 110
    contains_result = 'key' in cache
    getitem_result = True
    try:
        getitem_result = cache['key'] == 'value'
    except KeyError:
        getitem_result = False
    assert contains_result == getitem_result, f'At exact boundary: __contains__={contains_result}, __getitem__={getitem_result} - INCONSISTENT!'
if __name__ == '__main__':
    test_contains_vs_getitem_boundary()
    test_contains_inclusive_boundary()
    test_iter_inclusive_boundary()
    test_delitem_inclusive_boundary()
    print('All tests passed!')
