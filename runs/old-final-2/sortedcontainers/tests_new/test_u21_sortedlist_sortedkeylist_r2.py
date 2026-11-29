"""Tests for SortedKeyList.bisect_key_right, count, copy, index - targeting risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from operator import neg
from sortedcontainers import SortedKeyList

class TestIndex:
    """Test index method."""

    def test_index_stop_boundary(self):
        """Stop at exact boundary."""
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        assert skl.index(3, stop=3) == 2
        with pytest.raises(ValueError):
            skl.index(3, stop=2)
