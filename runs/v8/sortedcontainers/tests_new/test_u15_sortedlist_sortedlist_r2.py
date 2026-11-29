"""Tests for SortedList index, __add__, __iadd__, __mul__, __imul__ focusing on risk points."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestIndexNegativeIndicesBoundary:
    """Test negative indices at exact boundaries."""

    def test_index_with_stop_at_negative_one(self):
        """stop=-1 should exclude last element."""
        sl = SortedList([1, 2, 3, 4, 5])
        idx = sl.index(4, stop=-1)
        assert idx == 3

    def test_index_with_start_and_stop_negative(self):
        """Negative start and stop should work together."""
        sl = SortedList([1, 2, 3, 4, 5])
        idx = sl.index(3, start=-3, stop=-1)
        assert idx == 2
