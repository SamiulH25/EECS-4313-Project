from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_boundary_one_above():
    """Test delitem with slice where len > 8 * (stop - start)"""
    sl = SortedList(range(9))
    del sl[0:1]
    assert list(sl) == list(range(1, 9))

def test_delitem_slice_boundary_17():
    """Test delitem with 17 elements, slice of 2"""
    sl = SortedList(range(17))
    del sl[0:2]
    assert list(sl) == list(range(2, 17))
