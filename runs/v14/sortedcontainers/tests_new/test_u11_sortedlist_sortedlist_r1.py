"""Tests for SortedList __delitem__ and __getitem__ edge cases."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestDelitem:
    """Test __delitem__ edge cases."""

    def test_delitem_empty_slice_from_start(self):
        """Test del sl[:n] where start=0."""
        sl = SortedList(range(10))
        del sl[:5]
        assert list(sl) == [5, 6, 7, 8, 9]

    def test_delitem_empty_slice_to_end(self):
        """Test del sl[n:] where stop=len."""
        sl = SortedList(range(10))
        del sl[5:]
        assert list(sl) == [0, 1, 2, 3, 4]

    def test_delitem_slice_boundary_at_zero(self):
        """Test del sl[len(sl):] - delete entire list from end."""
        sl = SortedList(range(10))
        del sl[len(sl):]
        assert len(sl) == 0
        assert list(sl) == []

class TestCrossMethodConsistency:
    """Test consistency between different access methods."""

    def test_contains_agrees_with_getitem(self):
        """Test that 'x in sl' agrees with sl[x] succeeding."""
        sl = SortedList(range(100))
        for i in range(100):
            assert (i in sl) == (sl[i] is not None)

    def test_contains_agrees_with_getitem_negative(self):
        """Test that 'x in sl' agrees with sl[-x] succeeding."""
        sl = SortedList(range(100))
        for i in range(1, 101):
            assert (-i in sl) == (sl[-i] is not None)

    def test_delitem_does_not_change_contains(self):
        """Test that del sl[i] doesn't affect contains for other elements."""
        sl = SortedList(range(10))
        assert 5 in sl
        del sl[5]
        assert 5 not in sl
        assert 0 in sl
        assert 9 in sl

class TestHypothesis:
    """Randomized tests for edge cases."""

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_getitem_random_indices(self, items):
        """Test __getitem__ with random indices on random data."""
        sl = SortedList(items)
        for i in range(-len(sl), len(sl) + 1):
            try:
                result = sl[i]
                assert result in sl
            except IndexError:
                pass
