from sortedcontainers import *
from sortedcontainers import SortedList

def test_getitem_slice_start_stop_step_negative_two():
    """Test __getitem__ with start, stop, and step=-2."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = sl[4:0:-2]
    expected = [5, 3, 1]
    assert result == expected, f'Got {result}, expected {expected}'

def test_getitem_slice_start_stop_step_negative_four():
    """Test __getitem__ with start, stop, and step=-4."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = sl[4:0:-4]
    expected = [5, 1]
    assert result == expected, f'Got {result}, expected {expected}'

def test_getitem_slice_negative_step_boundary():
    """Test negative step with boundary values."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[4:0:-1] == [5, 4, 3, 2]
    assert sl[4:0:-2] == [5, 3, 1]
    assert sl[4:0:-3] == [5, 2]
    assert sl[4:0:-4] == [5, 1]
    assert sl[4:0:-5] == [5]
    assert sl[4:0:-6] == [5]

def test_getitem_slice_negative_step_empty():
    """Test negative step that yields empty result."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[3:0:-1] == [3, 2, 1]
    assert sl[2:0:-1] == [2, 1]
    assert sl[1:0:-1] == [1]

def test_getitem_slice_negative_step_reverse():
    """Test negative step with reversed order."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[5:0:-1] == [5, 4, 3, 2, 1]
    assert sl[5:0:-2] == [5, 3, 1]
    assert sl[5:0:-3] == [5, 2]
    assert sl[5:0:-4] == [5, 1]
    assert sl[5:0:-5] == [5]
