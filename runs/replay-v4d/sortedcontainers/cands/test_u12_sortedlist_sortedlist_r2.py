# -*- coding: utf-8 -*-
"""Tests for SortedList.islice and _islice focusing on untested branches."""
from sortedcontainers import *  # noqa: F401,F403

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


def test_islice_min_pos_equals_max_pos():
    """Test when min_pos == max_pos in _islice - should yield single sublist slice."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Slicing [2, 3] -> indices 2 to 3 (exclusive) -> just element at index 2
    result = list(sl.islice(2, 3))
    assert result == [3], f"Expected [3], got {result}"


def test_islice_min_pos_greater_than_max_pos():
    """Test when min_pos > max_pos - should return empty iterator."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Requesting a slice where start > stop should return empty
    result = list(sl.islice(3, 2))
    assert result == [], f"Expected [], got {result}"


def test_islice_single_sublist_reverse():
    """Test reverse slicing within a single sublist."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Slice [2, 4] reversed from one sublist
    result = list(sl.islice(2, 4, reverse=True))
    assert result == [4, 3], f"Expected [4, 3], got {result}"


def test_islice_multi_sublist_reverse_boundary():
    """Test reverse slicing across multiple sublists where next_pos == max_pos."""
    sl = SortedList(range(1000), key=lambda x: x % 10)
    # Force split into multiple sublists
    # Slice that spans exactly two sublists with next_pos == max_pos
    result = list(sl.islice(950, 960, reverse=True))
    # Should be descending order of the slice
    expected = sorted(result, reverse=True)
    assert result == expected, f"Expected descending, got {result}"


def test_islice_cross_multiple_sublists_reverse():
    """Test reverse slicing across three or more sublists."""
    sl = SortedList(range(1000), key=lambda x: x % 10)
    # This should trigger the multi-sublist reverse path
    result = list(sl.islice(50, 150, reverse=True))
    expected = sorted(result, reverse=True)
    assert result == expected, f"Expected descending order, got {result[:10]}...{result[-10:]}"


def test_islice_start_stop_equal():
    """Test when start equals stop - should return empty."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = list(sl.islice(3, 3))
    assert result == [], f"Expected [], got {result}"


def test_islice_negative_index_behavior():
    """Test islice with negative indices."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Negative start should work like Python's slice semantics
    result = list(sl.islice(-3, None))
    assert result == [3, 4, 5], f"Expected [3, 4, 5], got {result}"


def test_islice_with_key_function_split():
    """Test islice with a key function that causes splits."""
    sl = SortedList(range(20), key=lambda x: x // 5)
    # This creates 4 sublists: [0-4], [5-9], [10-14], [15-19]
    result = list(sl.islice(7, 17))
    expected = list(range(7, 17))
    assert result == expected, f"Expected {expected}, got {result}"


def test_islice_large_span_across_many_sublists():
    """Test islice spanning many sublists."""
    sl = SortedList(range(1000), key=lambda x: x % 7)
    # Creates ~143 sublists
    result = list(sl.islice(100, 500))
    expected = list(range(100, 500))
    assert result == expected, f"Expected {len(expected)} items, got {len(result)}"


@given(st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=20))
def test_islice_random_slices(data):
    """Randomized test for islice consistency."""
    sl = SortedList(data)
    # Test various slices
    for i in range(len(sl)):
        for j in range(i + 1, len(sl) + 1):
            result = list(sl.islice(i, j))
            expected = list(sl)[i:j]
            assert result == expected, f"Slice [{i}, {j}]: expected {expected}, got {result}"


@given(st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=20))
def test_islice_random_reversed_slices(data):
    """Randomized test for reversed islice consistency."""
    sl = SortedList(data)
    for i in range(len(sl)):
        for j in range(i + 1, len(sl) + 1):
            result = list(sl.islice(i, j, reverse=True))
            expected = list(reversed(list(sl)[i:j]))
            assert result == expected, f"Reversed slice [{i}, {j}]: expected {expected}, got {result}"
