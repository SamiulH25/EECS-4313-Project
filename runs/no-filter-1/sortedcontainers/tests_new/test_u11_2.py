from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_start0_stop_less_than_len():
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    del sl[0:5]
    assert list(sl) == [6, 7, 8, 9, 10], f'Expected [6, 7, 8, 9, 10], got {list(sl)}'

def test_delitem_slice_start_greater_than_0_stop_eq_len():
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    del sl[5:10]
    assert list(sl) == [1, 2, 3, 4, 5], f'Expected [1, 2, 3, 4, 5], got {list(sl)}'
