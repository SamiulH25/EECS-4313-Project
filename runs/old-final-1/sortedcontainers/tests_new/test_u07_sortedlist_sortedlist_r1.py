"""Tests for SortedList unit under test with focus on risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

@given(st.lists(st.integers(), max_size=50))
def test_random_contains_and_getitem(seq):
    """Test that contains and getitem are consistent."""
    sl = SortedList(seq)
    for item in seq:
        assert item in sl
        try:
            sl.index(item)
        except ValueError:
            assert item not in sl
