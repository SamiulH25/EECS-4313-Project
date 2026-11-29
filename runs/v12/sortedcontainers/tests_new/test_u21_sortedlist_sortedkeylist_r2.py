"""Tests for SortedKeyList methods targeting unexercised branches."""
from sortedcontainers import *
from operator import neg
from hypothesis import given, strategies as st
import pytest
from sortedcontainers import SortedKeyList

class TestIndex:
    """Tests for index method."""

    def test_index_negative_stop_zero(self):
        """Test index with negative stop of zero."""
        skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
        idx = skl.index(3, stop=0)
        assert idx == 2
