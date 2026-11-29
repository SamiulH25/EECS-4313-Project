"""Tests for SortedList __delitem__, __getitem__, __iter__, __reversed__."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

def test_delitem_slice_to_end():
    """Test deleting slice to end of list."""
    sl = SortedList('abcde')
    del sl[3:]
    assert list(sl) == ['a', 'b', 'c']
