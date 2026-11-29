"""Test SortedList._delete and _loc with focus on boundary conditions."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_delete_count_consistency():
    """Test that count remains consistent after deletion."""
    sl = SortedList([1, 2, 2, 3, 3, 3, 4])
    assert sl.count(3) == 3
    del sl[5]
    assert sl.count(3) == 2
    del sl[4]
    assert sl.count(3) == 1
