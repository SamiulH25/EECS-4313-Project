# -*- coding: utf-8 -*-
from sortedcontainers import SortedList
import pytest


def test_pop_negative_index_out_of_range():
    """Test that pop with negative index out of range raises IndexError."""
    sl = SortedList([1, 2, 3, 4, 5])
    with pytest.raises(IndexError):
        sl.pop(-100)


def test_pop_negative_index_valid_last_element():
    """Test that pop with -1 returns the last element."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl.pop(-1) == 5
    assert sl == SortedList([1, 2, 3, 4])


def test_pop_negative_index_valid_second_to_last():
    """Test that pop with -2 returns the second to last element."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl.pop(-2) == 4
    assert sl == SortedList([1, 2, 3, 5])


def test_pop_negative_index_valid_first():
    """Test that pop with -len returns the first element."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl.pop(-5) == 1
    assert sl == SortedList([2, 3, 4, 5])


def test_pop_empty_list():
    """Test that pop on empty list raises IndexError."""
    sl = SortedList()
    with pytest.raises(IndexError):
        sl.pop()


def test_pop_negative_one_on_empty_list():
    """Test that pop with -1 on empty list raises IndexError."""
    sl = SortedList()
    with pytest.raises(IndexError):
        sl.pop(-1)


def test_pop_negative_index_boundary():
    """Test pop with negative index at boundary."""
    sl = SortedList([1, 2, 3, 4, 5])
    # -5 should be the first element (index 0)
    assert sl.pop(-5) == 1
    assert sl == SortedList([2, 3, 4, 5])
    # After pop, -5 should be out of range
    with pytest.raises(IndexError):
        sl.pop(-5)


def test_pop_negative_index_boundary_after_pop():
    """Test pop with negative index at boundary after previous pop."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Pop the last element
    sl.pop(-1)
    # Now -4 should be the first element (index 0)
    assert sl.pop(-4) == 1
    assert sl == SortedList([2, 3, 4])


def test_pop_negative_index_middle():
    """Test pop with negative index for middle elements."""
    sl = SortedList([1, 2, 3, 4, 5])
    # -3 should be the third element from end (index 2)
    assert sl.pop(-3) == 3
    assert sl == SortedList([1, 2, 4, 5])


def test_pop_negative_index_single_element():
    """Test pop with negative index on single element list."""
    sl = SortedList([1])
    assert sl.pop(-1) == 1
    assert sl == SortedList([])


def test_pop_negative_index_two_elements():
    """Test pop with negative index on two element list."""
    sl = SortedList([1, 2])
    assert sl.pop(-1) == 2
    assert sl == SortedList([1])
    assert sl.pop(-1) == 1
    assert sl == SortedList([])
