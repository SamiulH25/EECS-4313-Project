"""Tests for SortedList.update, __contains__, discard, remove focusing on boundary conditions."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, settings, strategies as st

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
@settings(max_examples=50)
def test_contains_consistency_with_count(input_list):
    """Cross-check __contains__ with count method."""
    sl = SortedList(input_list)
    for val in set(input_list):
        if sl.count(val) > 0:
            assert val in sl
        else:
            assert val not in sl
