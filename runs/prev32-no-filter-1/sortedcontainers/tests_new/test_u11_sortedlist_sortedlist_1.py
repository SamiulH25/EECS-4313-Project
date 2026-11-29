from sortedcontainers import *
from sortedcontainers import SortedList

def test_getitem_slice_start_stop_step_negative():
    """Test __getitem__ with start, stop, and negative step."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[4:0:-2] == [5, 3, 1]

def test_getitem_slice_start_stop_step_negative_two():
    """Test __getitem__ with start, stop, and step=-2."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[4:0:-2] == [5, 3, 1]

def test_getitem_slice_start_stop_step_negative_four():
    """Test __getitem__ with start, stop, and step=-4."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[4:0:-4] == [5, 1]
