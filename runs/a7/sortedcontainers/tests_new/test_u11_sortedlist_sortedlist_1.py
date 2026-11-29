from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_boundary_2():
    """Test __delitem__ slice where stop == len"""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.__delitem__(slice(2, 5))
    assert len(sl) == 2
    assert list(sl) == [1, 2]
