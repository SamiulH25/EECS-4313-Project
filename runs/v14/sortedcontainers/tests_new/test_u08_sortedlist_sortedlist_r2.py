"""Tests for SortedList.update, __contains__, discard, remove."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestDiscard:
    """Test SortedList.discard method."""

    def test_discard_existing_value(self):
        """Discard a value that exists."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert sl == [1, 2, 4, 5]

    def test_discard_single_element(self):
        """Discard the only element."""
        sl = SortedList([42])
        sl.discard(42)
        assert sl == []

    def test_discard_preserves_order(self):
        """Discard should maintain sorted order."""
        sl = SortedList([1, 2, 3, 4, 5, 6, 7])
        sl.discard(4)
        assert sl == [1, 2, 3, 5, 6, 7]

    def test_discard_agrees_with_remove_when_exists(self):
        """Discard should behave like remove when value exists."""
        sl1 = SortedList([1, 2, 3, 4, 5])
        sl2 = SortedList([1, 2, 3, 4, 5])
        sl1.discard(3)
        sl2.remove(3)
        assert sl1 == sl2

class TestRemove:
    """Test SortedList.remove method."""

    def test_remove_agrees_with_discard_when_exists(self):
        """Remove should behave like discard when value exists."""
        sl1 = SortedList([1, 2, 3, 4, 5])
        sl2 = SortedList([1, 2, 3, 4, 5])
        sl1.remove(3)
        sl2.discard(3)
        assert sl1 == sl2

class TestConsistencyAtBoundaries:
    """Test cross-method consistency at boundary conditions."""

    def test_discard_and_remove_consistency_when_exists(self):
        """discard(x) and remove(x) should produce same result when x exists."""
        for val in [1, 2, 3, 4, 5]:
            sl1 = SortedList([1, 2, 3, 4, 5])
            sl2 = SortedList([1, 2, 3, 4, 5])
            sl1.discard(val)
            sl2.remove(val)
            assert sl1 == sl2

class TestRandomizedConsistency:
    """Randomized tests comparing SortedList to reference implementation."""

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=15))
    def test_discard_vs_remove_vs_list_pop(self, values):
        """Discard/remove should work correctly with list operations."""
        sl = SortedList(values)
        ref = sorted(values)
        removed_val = None
        for val in values:
            if val in ref:
                removed_val = val
                break
        if removed_val is not None:
            sl.discard(removed_val)
            ref.remove(removed_val)
        assert list(sl) == ref
