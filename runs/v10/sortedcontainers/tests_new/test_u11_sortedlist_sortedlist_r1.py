"""Tests for SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__.

Tests focus on boundary conditions and risk points in the implementation.
"""
from sortedcontainers import *
import random
from sortedcontainers import SortedList
from hypothesis import given, strategies as st
from itertools import chain

def test_delitem_slice_partial_list():
    """Test deleting partial list via slice."""
    sl = SortedList('abcde')
    del sl[:3]
    assert list(sl) == ['d', 'e']
    sl = SortedList('abcde')
    del sl[2:]
    assert list(sl) == ['a', 'b']
    sl = SortedList('abcde')
    del sl[1:4]
    assert list(sl) == ['a', 'e']
