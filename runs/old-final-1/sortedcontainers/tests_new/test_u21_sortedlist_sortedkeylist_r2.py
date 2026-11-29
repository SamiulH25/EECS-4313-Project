"""Tests for SortedKeyList methods with focus on untested risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from operator import neg
from sortedcontainers import SortedKeyList

class TestIndexEdgeCases:
    """Test index method edge cases and loop termination."""

    def test_index_value_past_stop(self):
        """L2486: Value after stop should not be found, break condition."""
        skl = SortedKeyList([1, 2, 3, 4, 5])
        with pytest.raises(ValueError):
            skl.index(5, stop=4)
