"""Tests for SortedList __delitem__, __getitem__, __iter__, __reversed__ focusing on risk points."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestDelitemSliceOptimizations:
    """Test the optimization path in __delitem__ that may have bugs at L789 and L791."""

    def test_delitem_slice_stop_equals_len_and_start_not_zero(self):
        """L789: stop == self._len should work even when start != 0. This tests 'or' logic."""
        sl = SortedList([1, 2, 3, 4, 5])
        del sl[2:5]
        assert list(sl) == [1, 2]
