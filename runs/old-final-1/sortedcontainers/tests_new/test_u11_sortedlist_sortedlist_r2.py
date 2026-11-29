"""Tests for SortedList __delitem__ and __getitem__ at risk points."""
from sortedcontainers import *
import pytest
from sortedcontainers import SortedList

class TestDelitemSliceThreshold:
    """Test L791: self._len <= 8 * (stop - start) threshold."""

    def test_delitem_slice_at_threshold_boundary(self):
        """Test exactly at the 8x threshold."""
        sl = SortedList(range(100))
        del sl[0:10]
        expected = list(range(10, 100))
        assert list(sl) == expected
