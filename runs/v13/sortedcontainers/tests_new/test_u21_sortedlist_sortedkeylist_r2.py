"""Tests for SortedKeyList.bisect_key_right, count, copy, index with boundary conditions."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList
from operator import neg, itemgetter

class TestIndexBoundary:
    """Test index boundary conditions (L2448-2462)."""

    def test_index_with_stop_excludes_value(self):
        """index with stop that excludes the value."""
        skl = SortedKeyList([1, 2, 3, 4, 5])
        with pytest.raises(ValueError):
            skl.index(5, stop=4)
