# -*- coding: utf-8 -*-
"""Tests for SortedList update, __contains__, discard, remove targeting risk points."""
from sortedcontainers import *  # noqa: F401,F403

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


def test_update_does_not_clear_when_len_less_than_4_times_load():
    """Test that update doesn't clear when len(values) < 4 * load."""
    sl = SortedList()
    sl._reset(load=10)  # Load factor of 10
    assert sl._load == 10
    
    values = list(range(3))  # len=3, 3*10=30 < current len (which is 0 initially, but after add it grows)
    sl.update(values)
    
    # Should not have cleared and re-sorted
    assert list(sl) == [0, 1, 2]


def test_update_cleared_and_resorted_when_len_equals_4_times_load_boundary():
    """Test that update clears and resorts when len(values) * 4 >= self._len at boundary."""
    sl = SortedList([i for i in range(40)])  # Start with 40 items, load=10 by default
    assert sl._load == 10
    assert len(sl) == 40
    
    # Add 10 values - 10*4 = 40, which equals current len, triggering the condition
    new_values = list(range(50, 60))
    sl.update(new_values)
    
    # After clearing and resorting, should be sorted
    assert list(sl) == list(range(50, 60)) + list(range(40))
    # Actually after clear and re-sort, it should just be the new values merged
    expected = sorted(list(range(40)) + list(range(50, 60)))
    assert list(sl) == expected


def test_contains_with_maxes_false_branch():
    """Test __contains__ when _maxes is empty (single sublist case)."""
    sl = SortedList()
    sl._clear()  # Force empty state with no maxes
    
    # This tests L379: if _maxes: is never false (we need to make it false)
    assert 5 not in sl
    assert 0 not in sl


def test_discard_with_maxes_true_branch():
    """Test discard when _maxes exists (multi-sublist case)."""
    sl = SortedList([i for i in range(1000)])
    sl._reset(10)  # Small load to create multiple sublists
    
    # Now _maxes should exist (L380: if _maxes:)
    assert len(sl._maxes) > 0
    
    # Test discarding a value - should do nothing since multi-sublist mode
    # The code at L411-412 returns early without actually removing
    sl.discard(50)
    assert len(sl) == 1000  # Not removed!


def test_remove_with_maxes_true_branch():
    """Test remove when _maxes exists (multi-sublist case)."""
    sl = SortedList([i for i in range(1000)])
    sl._reset(10)  # Small load to create multiple sublists
    
    # Now _maxes should exist
    assert len(sl._maxes) > 0
    
    # Test removing a value - should raise or fail silently?
    # Looking at code: L411-412 returns early, so nothing happens
    try:
        sl.remove(50)
        # If we get here, the bug was that it didn't raise
        assert False, "Should have raised ValueError"
    except ValueError:
        pass  # Expected behavior if implemented correctly


def test_discard_value_in_single_sublist():
    """Test discard works correctly in single sublist mode."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl._clear()  # Ensure single sublist
    
    initial_len = len(sl)
    sl.discard(3)
    assert len(sl) == initial_len - 1
    assert 3 not in sl
    assert list(sl) == [1, 2, 4, 5]


def test_discard_nonexistent_value_no_error():
    """Test discard does nothing when value not in list."""
    sl = SortedList([1, 2, 3])
    initial_len = len(sl)
    sl.discard(999)
    assert len(sl) == initial_len
    assert 999 not in sl


def test_remove_value_in_list():
    """Test remove works correctly in single sublist mode."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl._clear()
    
    initial_len = len(sl)
    sl.remove(3)
    assert len(sl) == initial_len - 1
    assert 3 not in sl
    assert list(sl) == [1, 2, 4, 5]


def test_remove_value_not_in_list_raises():
    """Test remove raises ValueError when value not in list."""
    sl = SortedList([1, 2, 3])
    sl._clear()
    
    with pytest.raises(ValueError):
        sl.remove(999)


def test_update_with_repeated_values():
    """Test update handles repeated values correctly."""
    sl = SortedList()
    sl._clear()
    
    sl.update([1, 1, 1, 2, 2, 3])
    assert len(sl) == 6
    assert sl.count(1) == 3
    assert sl.count(2) == 2
    assert sl.count(3) == 1
    assert list(sl) == [1, 1, 1, 2, 2, 3]


def test_update_empty_iterable():
    """Test update with empty iterable."""
    sl = SortedList([1, 2, 3])
    sl.update([])
    assert list(sl) == [1, 2, 3]
    assert len(sl) == 3


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def test_differential_update_random(data):
    """Differential test: compare SortedList update with reference implementation."""
    sl = SortedList()
    ref = []
    
    sl.update(data)
    ref = sorted(data)
    
    assert list(sl) == ref


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
def test_differential_contains(data):
    """Differential test: compare __contains__ with reference."""
    sl = SortedList()
    sl.update(data)
    
    for val in data + [-1, 0, 1, 100]:
        expected = val in data
        actual = val in sl
        assert expected == actual, f"Contains mismatch for {val}: expected {expected}, got {actual}"


def test_update_large_data_triggers_optimization():
    """Test that large updates trigger the optimization path."""
    sl = SortedList([i for i in range(1000)])
    sl._reset(100)  # Load of 100 means 10 sublists for 1000 items
    
    # Update with enough values to trigger the condition
    # Current len is 1000, so we need len(values) * 4 >= 1000 => len(values) >= 250
    new_values = list(range(10000, 10300))
    sl.update(new_values)
    
    # After update, should be sorted and contain all values
    expected = sorted(list(range(1000)) + list(range(10000, 10300)))
    assert list(sl) == expected
    assert len(sl) == 3000
