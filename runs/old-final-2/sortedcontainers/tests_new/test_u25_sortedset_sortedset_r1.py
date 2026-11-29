"""Tests for SortedSet focusing on risk points in add, count, discard."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_add_empty_set():
    """Test add on empty set."""
    ss = SortedSet()
    ss.add(1)
    assert len(ss) == 1
    assert 1 in ss

def test_count_absent():
    """Test count returns 0 for absent value (risk point L400)."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(4) == 0

def test_count_boundary():
    """Test count at boundary - value just below and above."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert ss.count(3) == 1
    assert ss.count(2) == 1
    assert ss.count(5) == 1
    assert ss.count(0) == 0
    assert ss.count(6) == 0

def test_discard_present():
    """Test discard removes present value."""
    ss = SortedSet([1, 2, 3])
    ss.discard(2)
    assert 2 not in ss
    assert len(ss) == 2

def test_discard_absent():
    """Test discard does nothing on absent value (risk point L420)."""
    ss = SortedSet([1, 2, 3])
    ss.discard(4)
    assert 4 not in ss
    assert len(ss) == 3

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
def test_count_random_values(values):
    """Test count with random values using hypothesis."""
    ss = SortedSet(values)
    for v in values:
        if v in ss:
            assert ss.count(v) == 1
        else:
            assert ss.count(v) == 0
