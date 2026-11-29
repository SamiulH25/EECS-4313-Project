"""Tests for SortedList.index, __add__, __iadd__ focusing on boundary conditions."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestIndexBoundaryConditions:
    """Test index method boundary conditions and comparisons."""

    def test_index_negative_stop_equals_boundary(self):
        """Test negative stop that equals boundary after conversion."""
        sl = SortedList([1, 2, 3, 4, 5])
        result = sl.index(5, start=0, stop=-1)
        assert result == 4

class TestIndexWithNegativeIndices:
    """Test index method with negative indices at boundaries."""

    def test_index_negative_stop_boundary(self):
        """Test negative stop that equals boundary after conversion."""
        sl = SortedList([1, 2, 3, 4, 5])
        result = sl.index(5, start=0, stop=-1)
        assert result == 4

    def test_index_both_negative_boundary(self):
        """Test both start and stop negative at boundaries."""
        sl = SortedList([1, 2, 3, 4, 5])
        result = sl.index(4, start=-2, stop=-1)
        assert result == 3
