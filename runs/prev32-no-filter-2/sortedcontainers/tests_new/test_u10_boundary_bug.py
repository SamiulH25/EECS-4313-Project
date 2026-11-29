from sortedcontainers import *
from sortedcontainers import SortedList

def test_pos_boundary_at_end_of_second_list():
    """Test boundary at end of second list"""
    sl = SortedList()
    sl.update([1, 2, 3])
    sl.add(4)
    assert sl[4] == 4

def test_pos_boundary_at_end_of_third_list():
    """Test boundary at end of third list"""
    sl = SortedList()
    sl.update([1, 2, 3, 4, 5])
    sl.add(6)
    sl.add(7)
    assert sl[7] == 7

def test_pos_boundary_at_start_of_third_list():
    """Test boundary at start of third list"""
    sl = SortedList()
    sl.update([1, 2, 3, 4, 5])
    sl.add(6)
    sl.add(7)
    assert sl[6] == 6
