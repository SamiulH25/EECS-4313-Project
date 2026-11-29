"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestBisectLeft:
    """Test bisect_left implementation."""

    def test_empty_list(self):
        sl = SortedList()
        assert sl.bisect_left(5) == 0

    @given(st.integers(-100, 100), st.lists(st.integers(), min_size=0, max_size=10))
    def test_random_values(self, value, lst):
        sl = SortedList(lst)
        import bisect
        expected = bisect.bisect_left(list(sl), value)
        actual = sl.bisect_left(value)
        assert actual == expected

class TestBisectRight:
    """Test bisect_right implementation."""

    def test_empty_list(self):
        sl = SortedList()
        assert sl.bisect_right(5) == 0

    @given(st.integers(-100, 100), st.lists(st.integers(), min_size=0, max_size=10))
    def test_random_values(self, value, lst):
        sl = SortedList(lst)
        import bisect
        expected = bisect.bisect_right(list(sl), value)
        actual = sl.bisect_right(value)
        assert actual == expected

class TestIrange:
    """Test irange implementation."""

    def test_empty_list(self):
        sl = SortedList()
        assert list(sl.irange()) == []
