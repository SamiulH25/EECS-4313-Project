"""Focused pytest tests for SortedList: index, __add__, __iadd__, __mul__, __imul__."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestSortedListIndex:

    def test_index_with_negative_stop(self):
        sl = SortedList('abcde')
        assert sl.index('c', stop=-1) == 2

class TestBoundaryConditions:

    def test_index_at_exact_boundaries(self):
        """Test index with values exactly at boundaries."""
        sl = SortedList(range(10))
        assert sl.index(0) == 0
        assert sl.index(9) == 9
        assert sl.index(9, start=-1) == 9
        assert sl.index(0, stop=-1) == 0
