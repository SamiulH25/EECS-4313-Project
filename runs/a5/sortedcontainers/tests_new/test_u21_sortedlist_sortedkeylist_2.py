from sortedcontainers import *
from sortedcontainers import SortedKeyList
import random

def test_index_with_stop():
    """Index with stop parameter."""
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
    assert sl.index(3, stop=4) == 2
    assert sl.index(4, stop=5) == 3
    try:
        sl.index(5, stop=4)
        assert False, 'Should have raised ValueError'
    except ValueError:
        pass
if __name__ == '__main__':
    test_index_basic()
    test_index_not_found()
    test_index_negative()
    test_index_with_start()
    test_index_with_stop()
    test_index_with_start_stop()
    test_index_negative_start()
    test_index_negative_stop()
    test_index_negative_both()
    test_index_boundary_start()
    test_index_boundary_stop()
    test_index_empty()
    test_index_with_key_function()
    test_index_duplicates()
    print('All tests passed')
