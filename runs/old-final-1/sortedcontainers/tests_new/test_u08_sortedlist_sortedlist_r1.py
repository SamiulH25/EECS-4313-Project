"""Tests for SortedList.update, __contains__, discard, remove."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings
import hypothesis
from hypothesis import strategies as st
from sortedcontainers import SortedList

def test_contains_at_boundary_maxes():
    """Test __contains__ when pos equals len(_maxes)."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 10 not in sl
    assert 5 in sl
    assert 6 not in sl

def test_contains_value_in_list():
    """Test __contains__ with value in sorted list."""
    sl = SortedList([1, 3, 5, 7, 9])
    assert 1 in sl
    assert 3 in sl
    assert 5 in sl
    assert 7 in sl
    assert 9 in sl

def test_discard_value_in_list():
    """Test discard with value in sorted list."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]
    assert 3 not in sl

def test_discard_duplicate_values():
    """Test discard with duplicate values."""
    sl = SortedList([1, 1, 1, 2, 2, 2])
    sl.discard(1)
    assert list(sl) == [1, 1, 2, 2, 2]

def test_contains_agrees_with_reference():
    """Test __contains__ against a reference implementation."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    @settings(max_examples=100)
    def test(data):
        sl = SortedList(data)
        for v in data:
            in_sl = v in sl
            in_ref = v in sorted(data)
            assert in_sl == in_ref, f'Expected {v} in sl == {in_ref}, got {in_sl}'
    test()
