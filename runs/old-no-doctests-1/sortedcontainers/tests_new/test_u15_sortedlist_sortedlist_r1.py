"""Tests for SortedList.index, __add__, __iadd__, __mul__, __imul__"""
from sortedcontainers import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sortedcontainers import SortedList

class TestIndex:
    """Test SortedList.index method"""

    def test_index_negative_stop_boundary(self):
        """Negative stop at exact boundary should work"""
        sl = SortedList(['a', 'b', 'c', 'd', 'e'])
        assert sl.index('c', stop=-1) == 2
