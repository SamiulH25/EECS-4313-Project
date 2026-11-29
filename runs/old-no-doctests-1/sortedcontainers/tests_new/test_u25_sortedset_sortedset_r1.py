"""Tests for sortedcontainers.SortedSet - exposing injected bugs."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_count_value_not_in_set():
    """Count should return 0 for values not in the set."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(1) == 1
    assert ss.count(2) == 1
    assert ss.count(4) == 0

def test_discard_non_existing_value():
    """Discarding a non-existing value should be a no-op."""
    ss = SortedSet([1, 2, 3])
    ss.discard(100)
    assert 100 not in ss
    assert len(ss) == 3
    assert list(ss) == [1, 2, 3]

def test_copy_independent():
    """Copy should be independent from original."""
    ss = SortedSet([1, 2, 3])
    ss_copy = ss.copy()
    ss_copy.add(4)
    assert 4 not in ss
    assert 4 in ss_copy

def test_remove_existing_value():
    """Removing existing value should remove it."""
    ss = SortedSet([1, 2, 3])
    ss.remove(2)
    assert 2 not in ss
    assert len(ss) == 2

@given(st.lists(st.integers(-50, 50), min_size=1, max_size=12))
def test_count_consistency(values):
    """Count should be consistent with membership."""
    ss = SortedSet(values)
    for v in values:
        assert ss.count(v) == 1
    for v in range(-50, 51):
        if v not in values:
            assert ss.count(v) == 0
