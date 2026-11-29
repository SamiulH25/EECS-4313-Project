from sortedcontainers import *
from sortedcontainers import SortedList

def test_contains_boundary():
    """Test contains at boundaries"""
    sl = SortedList(range(100))
    assert 0 in sl
    assert 99 in sl
    assert 100 not in sl
    assert -1 not in sl
if __name__ == '__main__':
    test_pos_with_many_elements()
    test_index_with_many_elements()
    test_index_with_key()
    test_slice_with_many_elements()
    test_index_boundary()
    test_slice_boundary()
    test_pop_boundary()
    test_insert_boundary()
    test_bisect_boundary()
    test_count_boundary()
    test_contains_boundary()
    test_len_boundary()
    print('All tests passed!')
