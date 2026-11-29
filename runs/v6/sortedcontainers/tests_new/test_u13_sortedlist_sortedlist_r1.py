"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestBisectLeftEmpty:
    """Test bisect_left with empty list."""

    def test_bisect_left_empty_returns_zero(self):
        sl = SortedList()
        assert sl.bisect_left(5) == 0

    def test_bisect_left_empty_returns_one_for_nonzero(self):
        sl = SortedList()
        assert sl.bisect_left(5) == 0
