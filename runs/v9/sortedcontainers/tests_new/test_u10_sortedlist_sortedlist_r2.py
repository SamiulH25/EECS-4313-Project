"""Tests for SortedList._pos and _build_index focusing on boundary conditions."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestDifferentialModelBased:
    """Differential tests comparing against reference implementation."""

    @given(st.lists(st.integers(), min_size=0, max_size=20))
    def test_sortedList_contains_agrees_with_in(self, values):
        """'in' operator should agree with list containment."""
        sl = SortedList(values)
        ref = sorted(values)
        for v in values:
            assert (v in sl) == (v in ref)

    @given(st.lists(st.integers(), min_size=0, max_size=20))
    def test_sortedList_bisect_left_agrees_with_list_insertion_point(self, values):
        """bisect_left should return correct insertion point."""
        sl = SortedList(values)
        ref = sorted(values)
        test_values = [-10, 0, 10, 100]
        for v in test_values:
            sl_idx = sl.bisect_left(v)
            manual_idx = 0
            for i, x in enumerate(ref):
                if x < v:
                    manual_idx = i + 1
                elif x == v:
                    break
            assert sl_idx == manual_idx, f'bisect_left mismatch for {v}'
