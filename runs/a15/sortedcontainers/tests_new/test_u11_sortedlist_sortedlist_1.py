from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_boundary_less():
    sl = SortedList([1, 2, 3, 4, 5])
    sl.__delitem__(slice(0, 4))
    assert len(sl) == 1
    assert sl[0] == 5
