"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
import random
from sortedcontainers import SortedList
from bisect import bisect_left as std_bisect_left, bisect_right as std_bisect_right

def prop_bisect_left_empty(r):
    """bisect_left on empty list should return 0, not 1."""
    sl = SortedList()
    result = sl.bisect_left(42)
    assert result == 0, f'Empty list bisect_left should return 0, got {result}'

def prop_bisect_right_empty(r):
    """bisect_right on empty list should return 0."""
    sl = SortedList()
    result = sl.bisect_right(42)
    assert result == 0, f'Empty list bisect_right should return 0, got {result}'

def prop_bisect_left_agrees_with_stdlib(r):
    """SortedList.bisect_left should match Python's bisect_left."""
    values = r.lists(sample_size=20, item_type=st.integers(-100, 100))
    sl = SortedList(values)
    for v in values:
        sl_result = sl.bisect_left(v)
        std_result = std_bisect_left(list(sl), v)
        assert sl_result == std_result, f'bisect_left({v}): SortedList={sl_result}, stdlib={std_result}, list={list(sl)}'

def prop_bisect_right_agrees_with_stdlib(r):
    """SortedList.bisect_right should match Python's bisect_right."""
    values = r.lists(sample_size=20, item_type=st.integers(-100, 100))
    sl = SortedList(values)
    for v in values:
        sl_result = sl.bisect_right(v)
        std_result = std_bisect_right(list(sl), v)
        assert sl_result == std_result, f'bisect_right({v}): SortedList={sl_result}, stdlib={std_result}, list={list(sl)}'

def prop_irange_empty_min_max(r):
    """irange with no bounds should return all elements."""
    values = r.lists(sample_size=10, item_type=st.integers(-50, 50))
    sl = SortedList(values)
    result = list(sl.irange())
    assert result == list(sl), f'irange() should return all elements: {result} vs {list(sl)}'

def prop_irange_single_element(r):
    """irange on single element list."""
    sl = SortedList([5])
    assert list(sl.irange()) == [5]
    assert list(sl.irange(5, 5)) == [5]
    assert list(sl.irange(5, 5, inclusive=(False, False))) == []

def prop_irange_boundary_inclusive(r):
    """irange with inclusive=True should include boundary values."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert list(sl.irange(1, 5, inclusive=(True, True))) == [1, 2, 3, 4, 5]
    assert list(sl.irange(1, 5, inclusive=(False, False))) == [2, 3, 4]
    assert list(sl.irange(1, 5, inclusive=(True, False))) == [1, 2, 3, 4]
    assert list(sl.irange(1, 5, inclusive=(False, True))) == [2, 3, 4, 5]

def prop_irange_out_of_bounds(r):
    """irange with out-of-bounds values should return empty."""
    sl = SortedList([1, 2, 3])
    assert list(sl.irange(10, 20)) == []
    assert list(sl.irange(-100, -50)) == []
    assert list(sl.irange(5, 10)) == []
    assert list(sl.irange(0, 0)) == []

def prop_irange_reverse_order(r):
    """irange with reverse=True should yield values in reverse order."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = list(sl.irange(2, 4, reverse=True))
    assert result == [4, 3], f'Expected [4, 3], got {result}'

def prop_len_agrees_with_list_len(r):
    """SortedList.__len__ should match len(list(sl))."""
    values = r.lists(sample_size=15, item_type=st.integers(-100, 100))
    sl = SortedList(values)
    assert len(sl) == len(list(sl)), f'len mismatch: {len(sl)} vs {len(list(sl))}'

def test_bisect_left_empty_returns_zero():
    """bisect_left on empty list should return 0."""
    sl = SortedList()
    assert sl.bisect_left(100) == 0

def test_bisect_left_boundary_values():
    """bisect_left at boundary values."""
    sl = SortedList([])
    assert sl.bisect_left(0) == 0
    sl = SortedList([1])
    assert sl.bisect_left(0) == 0
    assert sl.bisect_left(1) == 0
    assert sl.bisect_left(2) == 1

def test_prop_bisect_left_empty_seed0():
    prop_bisect_left_empty(random.Random(0))

def test_prop_bisect_left_empty_seed1():
    prop_bisect_left_empty(random.Random(1))
