"""Test SortedList._delete and _loc at risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
import random
from sortedcontainers import SortedList

class TestCrossMethodConsistency:
    """Tests ensuring consistency between different methods."""

    def test_contains_and_getitem_after_deletion(self):
        """Test that contains and getitem agree after deletions."""
        sl = SortedList(range(20))
        del sl[5]
        del sl[10]
        del sl[15]
        for i in range(len(sl)):
            try:
                _ = sl[i]
                assert sl[i] in sl
            except IndexError:
                assert sl[i] not in sl, 'getitem worked but contains says not present'
