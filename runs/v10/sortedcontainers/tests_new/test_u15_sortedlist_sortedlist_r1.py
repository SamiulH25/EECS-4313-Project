"""Pytest tests for SortedList index, __add__, __iadd__, __mul__, __imul__."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestSortedListIndex:
    """Tests for SortedList.index method."""

    def test_index_stop_negative(self):
        sl = SortedList(['a', 'b', 'c', 'd', 'e'])
        assert sl.index('c', stop=-2) == 2
