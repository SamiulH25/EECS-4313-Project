from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st

def test_count_returns_zero_when_absent():
    """count should return 0 for values not in the set (L400 bug check)."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(0) == 0
    assert ss.count(5) == 0
    assert ss.count(100) == 0

def test_copy():
    """copy should return a shallow copy."""
    ss = SortedSet([1, 2, 3])
    ss_copy = ss.copy()
    assert ss_copy == ss
    assert ss_copy is not ss
    ss_copy.add(4)
    assert 4 not in ss

@given(st.lists(st.integers(min_value=-5, max_value=5), max_size=10))
def test_count_multiple_values(values):
    """count should work correctly for multiple values."""
    ss = SortedSet(values)
    for v in values:
        assert ss.count(v) == 1
    for v in range(-10, 10):
        if v not in ss:
            assert ss.count(v) == 0
