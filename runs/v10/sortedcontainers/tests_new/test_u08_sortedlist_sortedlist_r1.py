"""Test SortedList update, __contains__, discard, remove methods."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestContains:
    """Tests for SortedList.__contains__ method."""

    def test_contains_true(self):
        """Element present in list."""
        sl = SortedList([1, 2, 3])
        assert 2 in sl

    def test_contains_boundary_first(self):
        """Contains at first element."""
        sl = SortedList([1, 2, 3])
        assert 1 in sl

    def test_contains_boundary_last(self):
        """Contains at last element."""
        sl = SortedList([1, 2, 3])
        assert 3 in sl

class TestDiscard:
    """Tests for SortedList.discard method."""

    def test_discard_present(self):
        """Discard removes element if present."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert list(sl) == [1, 2, 4, 5]

    def test_discard_preserves_order(self):
        """Discard maintains sorted order."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert list(sl) == [1, 2, 4, 5]

class TestDifferential:
    """Differential tests comparing SortedList against reference implementation."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_contains_vs_reference(self, values):
        """Contains check matches list membership."""
        sl = SortedList(values)
        for v in range(-100, 101):
            expected = v in values
            actual = v in sl
            assert expected == actual, f'Failed for value {v}: expected {expected}, got {actual}'

class TestBoundaryConditions:
    """Tests focusing on boundary conditions."""

    def test_discard_boundary_first(self):
        """Discard first element."""
        sl = SortedList([1, 2, 3])
        sl.discard(1)
        assert list(sl) == [2, 3]

    def test_discard_boundary_last(self):
        """Discard last element."""
        sl = SortedList([1, 2, 3])
        sl.discard(3)
        assert list(sl) == [1, 2]

    def test_contains_boundary_equal(self):
        """Contains with value equal to boundary."""
        sl = SortedList([1, 2, 3])
        assert 1 in sl
        assert 3 in sl
