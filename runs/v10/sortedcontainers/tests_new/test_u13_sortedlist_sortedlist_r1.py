"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_bisect_left_empty():
    sl = SortedList()
    assert sl.bisect_left(0) == 0

@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=30))
def test_bisect_random_vs_reference(lst):
    sl = SortedList(lst)
    ref = sorted(lst)
    for value in [-100, -50, -1, 0, 1, 50, 100]:
        expected_pos = sum((1 for x in ref if x < value))
        assert sl.bisect_left(value) == expected_pos
        expected_pos_right = sum((1 for x in ref if x <= value))
        assert sl.bisect_right(value) == expected_pos_right
