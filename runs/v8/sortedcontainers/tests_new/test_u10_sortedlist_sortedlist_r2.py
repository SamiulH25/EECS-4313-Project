from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestDifferentialModelBased:
    """Differential tests comparing SortedList against reference implementation."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_contains_agrees_with_reference(self, values):
        """Test that __contains__ agrees with reference."""
        sl = SortedList(values)
        ref = set(sorted(values))
        for v in values:
            sl_has = v in sl
            ref_has = v in ref
            assert sl_has == ref_has, f'Contains mismatch for {v}: SL={sl_has}, ref={ref_has}'
