"""Tests for SortedList._delete and _loc methods - boundary and correctness tests."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

def test_delete_and_count_consistency():
    """Test that count is consistent after deletion."""
    sl = SortedList([1, 1, 1, 2, 2, 3])
    assert sl.count(1) == 3
    del sl[1]
    assert sl.count(1) == 2
    assert sl.count(2) == 2
    assert sl.count(3) == 1

def test_delete_with_duplicates():
    """Test deletion with duplicate values."""
    sl = SortedList([1, 1, 1, 1, 1])
    assert len(sl) == 5
    del sl[2]
    assert len(sl) == 4
    assert sl.count(1) == 4
