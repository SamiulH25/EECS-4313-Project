"""Tests for SortedList exposing bugs at risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_add_existing_value():
    """Test that add allows duplicates."""
    sl = SortedList([1, 2])
    sl.add(2)
    assert list(sl) == [1, 2, 2]
    assert sl.count(2) == 2

def test_count_correct_occurrences():
    """Test count returns correct number of occurrences."""
    sl = SortedList([1, 2, 2, 2, 3])
    assert sl.count(2) == 3
    assert sl.count(1) == 1
    assert sl.count(5) == 0

def test_contains_works():
    """Test __contains__ works correctly."""
    sl = SortedList([1, 2, 3])
    assert 2 in sl
    assert 5 not in sl

def test_discard_safely():
    """Test discard doesn't raise if element not present."""
    sl = SortedList([1, 2, 3])
    sl.discard(5)
    assert list(sl) == [1, 2, 3]
    sl.discard(2)
    assert list(sl) == [1, 3]
