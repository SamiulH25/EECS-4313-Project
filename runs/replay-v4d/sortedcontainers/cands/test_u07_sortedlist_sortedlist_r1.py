# -*- coding: utf-8 -*-
"""Tests for SortedList exposing bugs at risk points."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


def test_init_empty():
    """Test that an empty SortedList initializes correctly."""
    sl = SortedList()
    assert sl._len == 0
    assert sl._lists == []
    assert sl._maxes == []
    assert sl._index == []
    assert sl._offset == 0


def test_init_with_iterable():
    """Test initialization with an iterable of values."""
    sl = SortedList([3, 1, 2])
    assert list(sl) == [1, 2, 3]


def test_key_is_none_for_regular_list():
    """Test that key is None for a regular SortedList (not SortedKeyList)."""
    sl = SortedList()
    assert sl.key is None


@given(st.lists(st.integers(), min_size=0, max_size=5))
def test_differential_init_vs_builtin(values):
    """Differential test: SortedList init should match sorted(list(iterable))."""
    sl = SortedList(values)
    expected = sorted(values)
    assert list(sl) == expected


def test_add_single_value():
    """Test adding a single value to an empty list."""
    sl = SortedList()
    sl.add(5)
    assert list(sl) == [5]
    assert sl._len == 1


def test_add_multiple_values():
    """Test adding multiple values maintains sorted order."""
    sl = SortedList()
    sl.add(3)
    sl.add(1)
    sl.add(2)
    assert list(sl) == [1, 2, 3]
    assert sl._len == 3


def test_add_existing_value():
    """Test that add allows duplicates."""
    sl = SortedList([1, 2])
    sl.add(2)
    assert list(sl) == [1, 2, 2]
    assert sl.count(2) == 2


def test_add_expands_at_boundary_load_factor():
    """Test that sublist expansion happens when len > load * 2."""
    # With default load factor 1000, we need more than 2000 elements
    # For testing, let's use a smaller load factor
    sl = SortedList(range(100), load=10)  # load=10 means split at > 20
    assert len(sl._lists) == 1  # Should be one sublist initially
    # Add enough to trigger expansion
    for i in range(100, 300):
        sl.add(i)
    # After adding 200 more, total is 300, which is > 2*10, so should expand
    assert len(sl._lists) >= 2


def test_clear_removes_all():
    """Test that clear removes all elements."""
    sl = SortedList([1, 2, 3])
    sl.clear()
    assert sl._len == 0
    assert sl._lists == []
    assert sl._maxes == []
    assert sl._index == []
    assert sl._offset == 0


def test_reset_preserves_values():
    """Test that _reset preserves values but changes load factor."""
    sl = SortedList(range(100))
    old_len = len(sl)
    sl._reset(50)
    assert len(sl) == old_len
    assert sl._load == 50
    assert list(sl) == list(range(100))


def test_bisect_left_boundary():
    """Test bisect_left at exact boundaries."""
    sl = SortedList([1, 3, 5])
    assert sl.bisect_left(1) == 0
    assert sl.bisect_left(3) == 1
    assert sl.bisect_left(4) == 2
    assert sl.bisect_left(5) == 2
    assert sl.bisect_left(6) == 3


def test_bisect_right_boundary():
    """Test bisect_right at exact boundaries."""
    sl = SortedList([1, 3, 5])
    assert sl.bisect_right(1) == 1
    assert sl.bisect_right(3) == 2
    assert sl.bisect_right(4) == 3
    assert sl.bisect_right(5) == 3
    assert sl.bisect_right(6) == 3


def test_count_correct_occurrences():
    """Test count returns correct number of occurrences."""
    sl = SortedList([1, 2, 2, 2, 3])
    assert sl.count(2) == 3
    assert sl.count(1) == 1
    assert sl.count(5) == 0


def test_index_returns_first_position():
    """Test index returns first position of value."""
    sl = SortedList([1, 2, 2, 2, 3])
    assert sl.index(2) == 1
    assert sl.index(1) == 0
    assert sl.index(3) == 4


def test_pop_from_end():
    """Test pop from end of list."""
    sl = SortedList([1, 2, 3])
    val = sl.pop()
    assert val == 3
    assert list(sl) == [1, 2]


def test_pop_from_start():
    """Test pop from start of list."""
    sl = SortedList([1, 2, 3])
    val = sl.pop(0)
    assert val == 1
    assert list(sl) == [2, 3]


def test_update_adds_all():
    """Test update adds all values from iterable."""
    sl = SortedList([1, 3])
    sl.update([2, 2, 4])
    assert list(sl) == [1, 2, 2, 3, 4]
    assert sl._len == 5


@given(st.lists(st.integers(), min_size=0, max_size=20))
def test_differential_update_vs_builtin(values):
    """Differential test: update should match sorted(list(current) + new)."""
    sl = SortedList(sorted([1, 2, 3]))
    other = sorted(values)
    sl.update(other)
    expected = sorted([1, 2, 3] + values)
    assert list(sl) == expected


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


def test_remove_raises_if_missing():
    """Test remove raises ValueError if element not present."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(ValueError):
        sl.remove(5)


def test_irange_inclusive():
    """Test irange includes both endpoints by default."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = list(sl.irange(minimum=2, maximum=4))
    assert result == [2, 3, 4]


def test_mul_repeats_values():
    """Test multiplication repeats values."""
    sl = SortedList([1, 2, 3])
    doubled = sl * 2
    assert list(doubled) == [1, 2, 3, 1, 2, 3]
    assert len(doubled) == 6


def test_iadd_merges_lists():
    """Test in-place addition merges another list."""
    sl = SortedList([1, 3])
    sl += [2, 2, 4]
    assert list(sl) == [1, 2, 2, 3, 4]
    assert len(sl) == 5
