"""Focused pytest tests for SortedList.__delitem__, __getitem__, __setitem__, __iter__, __reversed__."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, settings, strategies as st

def test_delitem_slice_boundary_stop():
    """Test deletion ending at index equal to len (stop == self._len)."""
    sl = SortedList('abcde')
    del sl[2:]
    assert list(sl) == ['a', 'b']
