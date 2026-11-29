"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_bisect_left_empty():
    """bisect_left on empty list should return 0."""
    sl = SortedList()
    assert sl.bisect_left(100) == 0

@given(st.lists(st.integers(-100, 100), max_size=15))
def test_bisect_random_integers(data):
    """bisect_left and bisect_right work correctly on random integer lists."""
    sl = SortedList(data)
    for value in range(-100, 101):
        assert sl.bisect_left(value) == bisect_left_ref(sl, value)
        assert sl.bisect_right(value) == bisect_right_ref(sl, value)

def bisect_left_ref(sl, value):
    """Reference implementation of bisect_left."""
    import bisect
    return bisect.bisect_left(list(sl), value)

def bisect_right_ref(sl, value):
    """Reference implementation of bisect_right."""
    import bisect
    return bisect.bisect_right(list(sl), value)
