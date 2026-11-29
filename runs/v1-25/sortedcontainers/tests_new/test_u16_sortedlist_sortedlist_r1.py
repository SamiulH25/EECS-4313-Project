"""Tests for SortedList.__make_cmp, __reduce__, __repr__, and _check."""
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class Test__make_cmp:
    """Test the comparator methods (__eq__, __ne__, etc.)."""

    def test_not_implement_non_sequence(self):
        sl = SortedList([1, 2, 3])
        with pytest.raises(TypeError):
            sl == 'not a sequence'

class Test__reduce__:
    """Test __reduce__ for pickling support."""

    def test_round_trip_pickle(self):
        original = SortedList(['e', 'a', 'c', 'd', 'b'])
        reconstructed = original.__reduce__()[0](original.__reduce__()[1])
        assert list(reconstructed) == ['a', 'b', 'c', 'd', 'e']

class TestRandomizedBehavior:
    """Differential tests against reference implementations."""

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_makecmp_consistency(self, values):
        """Test that comparison methods are consistent."""
        sl = SortedList(values)
        other = list(values)
        eq_result = sl == other
        ne_result = sl != other
        assert not (eq_result and ne_result)
        lt_result = sl < other
        gt_result = sl > other
        le_result = sl <= other
        ge_result = sl >= other
        if eq_result:
            assert not lt_result
            assert not gt_result
            assert le_result
            assert ge_result
        else:
            assert lt_result and (not gt_result) and (not le_result) and (not ge_result) or (gt_result and (not lt_result) and (not ge_result) and (not le_result))
