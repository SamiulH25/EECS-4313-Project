from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_boundary_equal():
    """Test __delitem__ with slice where len == 8 * (stop - start) exactly"""
    sl = SortedList(range(100))
    sl2 = SortedList(range(80))
    del sl2[0:10]
    assert sl2[0] == 10
    assert len(sl2) == 70

def test_delitem_slice_boundary_just_over():
    """Test __delitem__ with slice where len > 8 * (stop - start) by 1"""
    sl = SortedList(range(100))
    sl2 = SortedList(range(100))
    del sl2[0:12]
    assert sl2[0] == 12
    assert sl2[11] == 23
