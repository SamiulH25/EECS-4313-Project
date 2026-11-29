"""Tests for SortedList._delete and _loc methods to expose injected bugs."""
from sortedcontainers import *
import pytest
from sortedcontainers import SortedList

class TestCrossMethodConsistency:
    """Metamorphic tests checking consistency across methods."""

    def test_delete_and_contains_consistency(self):
        """Contains check after delete should be accurate."""
        sl = SortedList([1, 2, 3, 4, 5])
        del sl[2]
        assert 3 not in sl
        assert 2 in sl
        assert 4 in sl
