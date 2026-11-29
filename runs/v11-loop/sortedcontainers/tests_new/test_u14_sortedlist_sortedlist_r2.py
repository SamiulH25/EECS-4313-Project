"""Tests for SortedList count, copy, append operations targeting risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestCopyOperations:
    """Tests for copy method and shallow copy semantics."""

    def test_copy_then_remove(self):
        """Test removing from copy doesn't affect original."""
        sl = SortedList([1, 2, 3])
        sl2 = sl.copy()
        sl2.remove(2)
        assert 2 in sl
