from sortedcontainers import *
'Tests for SortedList.__make_cmp, __reduce__, __repr__, _check focusing on untested risk points.'
import pytest
from sortedcontainers import SortedList
from operator import eq, ne
from hypothesis import given, strategies as st

@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=1, max_size=30))
def test_random_list_contains_consistency(data):
    """Differential test: contains consistency with random data."""
    ref = set()
    sl = SortedList()
    for val in data:
        ref.add(val)
        sl.add(val)
    for val in data:
        assert (val in sl) == (val in ref)
    for val in range(-100, 101):
        if val in ref:
            assert val in sl
        else:
            assert val not in sl
