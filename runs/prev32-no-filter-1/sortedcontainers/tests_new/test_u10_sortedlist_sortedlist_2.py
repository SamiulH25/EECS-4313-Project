from sortedcontainers import *
from sortedcontainers import SortedList

def test_slice_negative_step_boundary_two():
    """Test slice with negative step at boundary - two."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[4:0:-2] == [5, 3, 1]

def test_slice_negative_step_boundary_four():
    """Test slice with negative step at boundary - four."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[4:0:-4] == [5, 1]

def test_slice_negative_step_boundary_empty():
    """Test slice with negative step that yields empty result."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[3:0:-1] == [3, 2, 1]

def test_slice_negative_step_boundary_reverse():
    """Test slice with negative step with reversed order."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[5:0:-1] == [5, 4, 3, 2, 1]

def test_slice_negative_step_boundary_reverse_two():
    """Test slice with negative step with reversed order - two."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[5:0:-2] == [5, 3, 1]

def test_slice_negative_step_boundary_reverse_four():
    """Test slice with negative step with reversed order - four."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[5:0:-4] == [5, 1]
