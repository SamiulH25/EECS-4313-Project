"""Tests for SortedList index, __add__, __iadd__, __mul__, __imul__ methods.
Exposes bugs at risk points in the code."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_index_both_negative_start_stop():
    """Test index with both start and stop negative."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    assert sl.index('c', start=-4, stop=-2) == 2
