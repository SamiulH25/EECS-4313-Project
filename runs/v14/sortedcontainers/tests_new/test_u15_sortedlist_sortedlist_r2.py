from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import copy

class TestIndex:
    """Tests for SortedList.index() method."""

    def test_index_negative_stop_valid(self):
        """Test negative stop that maps to valid index."""
        sl = SortedList('abcde')
        assert sl.index('b', stop=-3) == 1
