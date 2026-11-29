from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import random

def test_delitem_slice_boundary_start_0():
    """Test deleting from start of list (start == 0)."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    del sl[0:2]
    assert list(sl) == ['c', 'd', 'e']

def test_delitem_slice_boundary_stop_len():
    """Test deleting to end of list (stop == self._len)."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    del sl[2:5]
    assert list(sl) == ['a', 'b']
