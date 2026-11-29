"""Tests for SortedList.update, __contains__, discard, remove - edge cases and boundaries."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
from sortedcontainers import SortedList

class TestContains:
    """Test SortedList.__contains__ with membership edge cases."""

    def test_contains_simple(self):
        """Basic membership test."""
        sl = SortedList([1, 2, 3, 4, 5])
        assert 3 in sl
        assert 10 not in sl

    def test_contains_at_beginning(self):
        """Membership at beginning of list."""
        sl = SortedList([1, 2, 3])
        assert 1 in sl

    def test_contains_at_end(self):
        """Membership at end of list."""
        sl = SortedList([1, 2, 3])
        assert 3 in sl

    def test_contains_duplicates(self):
        """Membership with duplicates."""
        sl = SortedList([1, 1, 2, 2])
        assert 1 in sl
        assert 2 in sl
        assert 3 not in sl

    def test_contains_agrees_with_getitem(self):
        """__contains__ should agree with __getitem__."""
        sl = SortedList([1, 2, 3, 4, 5])
        for i in range(len(sl)):
            value = sl[i]
            assert value in sl

    def test_contains_agrees_with_list(self):
        """__contains__ should agree with list iteration."""
        sl = SortedList([1, 2, 3, 4, 5])
        for value in sl:
            assert value in sl

class TestDiscard:
    """Test SortedList.discard with removal edge cases."""

    def test_discard_existing(self):
        """Discard existing value."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert list(sl) == [1, 2, 4, 5]

    def test_discard_multiple_times(self):
        """Discard same value multiple times."""
        sl = SortedList([1, 2, 3, 2, 1])
        sl.discard(2)
        sl.discard(2)
        assert list(sl) == [1, 1, 3]

    def test_discard_preserves_order(self):
        """Discard maintains sorted order."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert list(sl) == [1, 2, 4, 5]

    def test_discard_first(self):
        """Discard first element."""
        sl = SortedList([1, 2, 3])
        sl.discard(1)
        assert list(sl) == [2, 3]

    def test_discard_last(self):
        """Discard last element."""
        sl = SortedList([1, 2, 3])
        sl.discard(3)
        assert list(sl) == [1, 2]

class TestRemove:
    """Test SortedList.remove with removal edge cases."""

    def test_remove_agrees_with_contains(self):
        """remove should only succeed if value is in list."""
        sl = SortedList([1, 2, 3])
        for value in [1, 2, 3, 4, 5]:
            in_list = value in sl
            if in_list:
                sl.remove(value)
            else:
                with pytest.raises(ValueError):
                    sl.remove(value)

class TestDiscardRemoveBoundaries:
    """Test discard and remove at boundaries."""

    def test_discard_duplicates_preserves_count(self):
        """Discard duplicates preserves remaining count."""
        sl = SortedList([1, 1, 1, 1])
        sl.discard(1)
        assert len(sl) == 3
        assert list(sl) == [1, 1, 1]

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
@settings(max_examples=100)
def test_contains_consistency(values):
    """Randomized test: contains should be consistent with iteration."""
    sl = SortedList(values)
    for value in values:
        assert (value in sl) == (value in list(sl))

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
@settings(max_examples=100)
def test_discard_removes_correctly(values):
    """Randomized test: discard should remove values correctly."""
    sl = SortedList(values)
    for value in list(sl):
        sl.discard(value)
    assert len(sl) == 0
