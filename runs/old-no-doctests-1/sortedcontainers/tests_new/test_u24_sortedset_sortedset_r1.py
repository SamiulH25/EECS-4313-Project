"""Tests for SortedSet.__init__, _fromset, key, __contains__, __getitem__, __delitem__"""
from sortedcontainers import *
from operator import neg
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet
import pytest

def negate(value):
    return -value

def modulo(value):
    return value % 10

def test_contains_basic():
    """Test that __contains__ returns correct membership."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert 1 in ss
    assert 3 in ss
    assert 5 in ss
    assert 0 not in ss
    assert 6 not in ss

def test_contains_agrees_with_list():
    """Test that x in ss agrees with x in list(ss)."""
    ss = SortedSet([1, 2, 3, 4, 5])
    for i in range(10):
        assert (i in ss) == (i in list(ss))

def test_delitem_slice():
    """Test that __delitem__ with slice removes correct values."""
    ss = SortedSet('abcde')
    del ss[:2]
    assert list(ss) == ['c', 'd', 'e']
    assert len(ss) == 3
