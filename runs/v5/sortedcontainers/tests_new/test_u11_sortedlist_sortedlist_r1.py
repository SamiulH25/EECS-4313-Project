"""Test SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__."""
from sortedcontainers import *
import pytest
from sortedcontainers import SortedList

def test_delitem_slice_end_full_len():
    """Test deleting slice to end of list (stop == self._len)."""
    sl = SortedList('abcde')
    del sl[2:]
    assert list(sl) == ['a', 'b']

def test_delitem_slice_equal_length_optimization_boundary():
    """Test deletion when len <= 8 * (stop - start) boundary is met."""
    sl = SortedList(range(10))
    del sl[:5]
    assert list(sl) == [5, 6, 7, 8, 9]
