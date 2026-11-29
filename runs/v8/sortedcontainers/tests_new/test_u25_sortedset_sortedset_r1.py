"""Tests for SortedSet focusing on risk points in __make_cmp, __len__, __iter__, __reversed__, add, discard, count."""
from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st

def test_count_returns_zero_when_absent():
    """count(value) should return 0 if value is absent."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(4) == 0

@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=10))
def test_count_and_contains_consistency(data):
    """count(x) > 0 should agree with x in self for all x in data."""
    ss = SortedSet(data)
    for x in data + [-1, 0, 100]:
        has_it = x in ss
        count_gt_0 = ss.count(x) > 0
        assert has_it == count_gt_0
