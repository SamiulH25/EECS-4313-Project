"""Focused tests for SortedSet risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_count_returns_zero_for_absent_value():
    """count should return 0 when value is not in set."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(4) == 0

def test_discard_does_nothing_when_value_absent():
    """discard should silently do nothing if value is not a member."""
    ss = SortedSet([1, 2, 3])
    initial_len = len(ss)
    ss.discard(99)
    assert len(ss) == initial_len
    assert 99 not in ss

def test_discard_removes_value_when_present():
    """discard should remove the value if it's a member."""
    ss = SortedSet([1, 2, 3])
    ss.discard(2)
    assert 2 not in ss
    assert len(ss) == 2

@given(st.lists(st.integers(), max_size=20))
def test_count_agrees_with_set_contains(values):
    """count should be consistent with set membership for all values."""
    ss = SortedSet(values)
    for v in values + [-1, -2, 0, 1, len(values), len(values) + 1]:
        expected = 1 if v in ss else 0
        actual = ss.count(v)
        assert actual == expected, f'count({v})={actual}, expected {expected}'
