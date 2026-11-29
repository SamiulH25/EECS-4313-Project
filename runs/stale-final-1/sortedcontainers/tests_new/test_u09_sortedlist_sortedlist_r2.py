"""Test SortedList _delete and _loc with boundary conditions."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestDeleteConsistency:
    """Test _delete consistency with other operations."""

    def test_delete_then_contains(self):
        """Delete and verify contains behavior."""
        sl = SortedList([1, 2, 3, 4, 5])
        del sl[2]
        assert 3 not in sl
        assert 2 in sl
        assert 4 in sl
