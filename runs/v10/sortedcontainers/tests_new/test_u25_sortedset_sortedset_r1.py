"""Tests for SortedSet that expose bugs at risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_count_returns_0_for_absent_value():
    """SortedSet.count should return 0 when value is absent (risk point L400)."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(4) == 0

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
def test_count_vs_contains_random(values):
    """count(x) > 0 should be equivalent to x in ss for random values."""
    ss = SortedSet(values)
    for v in values + [-1, 0, 1000]:
        count_result = ss.count(v)
        contains_result = v in ss
        assert (count_result > 0) == contains_result, f'Failed for value {v}'
