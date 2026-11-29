"""Test SortedSet for bugs at risk points."""
from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, settings, strategies as st

def test_contains_true():
    """Value present should return True."""
    ss = SortedSet([1, 2, 3])
    assert 2 in ss

def test_contains_false():
    """Value absent should return False."""
    ss = SortedSet([1, 2, 3])
    assert 5 not in ss

def test_delitem_slice():
    """del item at slice should remove those elements."""
    ss = SortedSet('abcde')
    del ss[:2]
    assert list(ss) == ['c', 'd', 'e']

def test_differential_contains_vs_list_conversion_random():
    """Differential test: contains should agree with list conversion."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    @settings(max_examples=50)
    def check(values):
        ss = SortedSet(sorted(set(values)))
        for v in values:
            expected = v in ss
            actual = v in list(ss)
            assert expected == actual, f'Contains mismatch for {v}: {expected} vs {actual}'
    check()
