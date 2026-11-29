"""Test SortedList.irange, __len__, bisect_left, bisect_right with focus on risk points."""
from sortedcontainers import *
import pytest
from sortedcontainers import SortedList
from hypothesis import given, strategies as st

class TestBisectLeft:

    def test_bisect_left_empty(self):
        """bisect_left on empty list returns 0, not 1."""
        sl = SortedList()
        result = sl.bisect_left(5)
        assert result == 0
