"""Tests for SortedList.__delitem__, __getitem__, __iter__, __reversed__."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
from itertools import chain

def test_delitem_slice_at_boundary_length():
    """Test deletion when slice length equals threshold."""
    sl = SortedList(range(100))
    del sl[0:50]
    assert list(sl) == list(range(50, 100))
    sl = SortedList(range(100))
    del sl[0:100]
    assert list(sl) == []
    sl = SortedList(range(100))
    del sl[10:60]
    assert list(sl) == list(range(10)) + list(range(60, 100))
