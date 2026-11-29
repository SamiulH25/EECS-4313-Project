from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_boundary_stop_eq_len():
    """Test delitem with stop == len - the boundary case for off-by-one"""
    sl = SortedList([1, 2, 3, 4, 5])
    del sl[2:5]
    assert list(sl) == [1, 2]

def test_delitem_slice_boundary_start_eq_0():
    """Test delitem with start == 0"""
    sl = SortedList([1, 2, 3, 4, 5])
    del sl[:3]
    assert list(sl) == [4, 5]
if __name__ == '__main__':
    test_delitem_slice_boundary_stop_eq_len()
    test_delitem_slice_boundary_start_eq_0()
    test_delitem_slice_small_optimization_boundary()
    test_delitem_slice_len_minus_one()
    test_getitem_slice_stop_eq_len()
    test_getitem_slice_stop_eq_len_minus_one()
    test_getitem_slice_start_0_stop_len()
    test_getitem_slice_single_element()
    test_getitem_slice_len_list_boundary()
    test_getitem_slice_middle_boundary()
    test_getitem_slice_stop_idx_equals_list_len()
    test_delitem_slice_len_8_threshold()
    test_getitem_slice_len_start_list_equals_stop_idx()
    print('All tests passed!')
