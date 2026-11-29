"""Tests for SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__"""
from sortedcontainers import *
import pytest
from sortedcontainers import SortedList

def test_delitem_slice_start_0_stop_not_len():
    """Test __delitem__ with start=0 but stop < len."""
    sl = SortedList('abcde')
    del sl[0:3]
    assert list(sl) == ['d', 'e']

def test_delitem_slice_start_not_0_stop_len():
    """Test __delitem__ with start > 0 but stop == len."""
    sl = SortedList('abcde')
    del sl[2:5]
    assert list(sl) == ['a', 'b']

def test_delitem_slice_step_1_boundary():
    """Test __delitem__ with step=1 at boundary start < stop."""
    sl = SortedList('abcde')
    del sl[0:2]
    assert list(sl) == ['c', 'd', 'e']
