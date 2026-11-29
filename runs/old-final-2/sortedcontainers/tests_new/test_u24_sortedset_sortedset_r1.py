"""Tests for SortedSet unit u24 - sortedset.sortedset module."""
from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st

def negate(value):
    """Simple key function for testing."""
    return -value

def modulo(value):
    """Another key function for testing."""
    return value % 10

def test_contains_with_value_present():
    """Test __contains__ with value that exists (risk point L209)."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert 3 in ss
    assert ss.__contains__(3) is True

def test_contains_with_value_absent():
    """Test __contains__ with value that doesn't exist (risk point L209)."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert 10 not in ss
    assert ss.__contains__(10) is False

def test_contains_with_key_function():
    """Test __contains__ works correctly with key function."""
    ss = SortedSet([1, 2, 3, 4, 5], key=negate)
    assert 3 in ss
    assert 10 not in ss
    assert ss.__contains__(3) is True
