from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
import hypothesis
from hypothesis import given, strategies as st

@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=1, max_size=30))
def test_differential_count_consistency(values):
    """Differential test: count should match manual counting."""
    sl = SortedList(values)
    seen = set()
    for val in values:
        if val not in seen:
            seen.add(val)
            manual_count = values.count(val)
            assert sl.count(val) == manual_count
