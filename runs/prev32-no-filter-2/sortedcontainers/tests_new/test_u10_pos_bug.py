from sortedcontainers import *
from sortedcontainers import SortedList

def test_pos_multiple_lists_boundary():
    sl = SortedList()
    sl.extend([1, 2, 3])
    sl.add(4)
    sl.add(5)
    sl.add(6)
    sl.add(7)
    sl.add(8)
    assert sl[3] == 3
    assert sl[4] == 4
    assert sl[8] == 8
