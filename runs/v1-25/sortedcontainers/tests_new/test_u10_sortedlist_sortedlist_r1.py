"""Tests for SortedList._pos and _build_index to expose injected bugs."""
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_pos_negative_one_past_last_length():
    """Test -idx > last_len boundary case."""
    sl = SortedList([1, 2, 3])
    lists_idx, sub_idx = sl._pos(-4)
    assert lists_idx == 0
    assert sub_idx == 2

def test_pos_first_in_second_list():
    """Test index that falls into second sublist."""
    sl = SortedList([1, 2, 3, 4, 5])
    lists_idx, sub_idx = sl._pos(3)
    assert lists_idx == 1
    assert sub_idx == 0

def test_build_index_two_lists():
    """Test _build_index with two sublists."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl._build_index()
    assert sl._offset == 1
    assert len(sl._index) >= 3

def test_build_index_after_additions():
    """Test _build_index works correctly after adding elements."""
    sl = SortedList()
    sl._build_index()
    assert sl._offset == 0
    sl.add(1)
    sl.add(2)
    sl.add(3)
    sl._build_index()
    assert sl._offset == 0
    assert len(sl._index) == 1
