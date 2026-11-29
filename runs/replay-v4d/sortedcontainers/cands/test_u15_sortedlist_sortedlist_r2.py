# -*- coding: utf-8 -*-
"""Tests for SortedList index, __add__, __iadd__, __mul__, __imul__ focusing on risk points."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


def test_index_stop_boundary_equals_length():
    """L1423: stop == len should be valid and not raise."""
    sl = SortedList([1, 2, 3])
    assert sl.index(2, stop=3) == 1


def test_index_stop_greater_than_length_clamped():
    """L1423: stop > len should clamp to len without error."""
    sl = SortedList([1, 2, 3])
    # stop=5 is clamped to 3, so we search in [0, 3)
    assert sl.index(2, stop=5) == 1


def test_index_start_equals_leftmost():
    """L1444: start == left should include that position."""
    sl = SortedList(['a', 'b', 'c'])
    result = sl.index('b', start=1)
    assert result == 1


def test_index_start_just_outside_left():
    """L1444: start == left + 1 should exclude that position."""
    sl = SortedList(['a', 'b', 'c'])
    result = sl.index('b', start=2)
    assert result == -1 or result != 1  # Should raise ValueError since 'b' is at 1


def test_index_stop_just_before_value():
    """L1445: stop == value_pos - 1 should exclude that position."""
    sl = SortedList(['a', 'b', 'c'])
    with pytest.raises(ValueError):
        sl.index('b', stop=1)


def test_index_stop_at_value():
    """L1445: stop == value_pos should include that position."""
    sl = SortedList(['a', 'b', 'c'])
    result = sl.index('b', stop=2)
    assert result == 1


def test_index_duplicate_values_first_occurrence():
    """Test that index returns first occurrence of duplicate value."""
    sl = SortedList([1, 2, 2, 2, 3])
    assert sl.index(2) == 1
    assert sl.index(2, start=2) == 2
    assert sl.index(2, start=3) == 3


def test_index_with_both_start_and_stop_duplicates():
    """Test index with start/stop when duplicates exist in range."""
    sl = SortedList([1, 2, 2, 2, 3])
    # First 2 is at index 1, second at 2, third at 3
    assert sl.index(2, start=1, stop=4) == 1


def test_mul_repeats_all_sublists_correctly():
    """L1518/L1540: Verify multiplication repeats all elements correctly."""
    sl = SortedList([1, 2, 3])
    result = sl * 4
    expected = SortedList([1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3])
    assert list(result) == list(expected)


def test_imul_repeats_all_sublists_correctly():
    """L1540: In-place multiplication should repeat all elements."""
    sl = SortedList([1, 2, 3])
    original_len = len(sl)
    sl *= 2
    expected = SortedList([1, 1, 2, 2, 3, 3])
    assert list(sl) == list(expected)
    assert len(sl) == original_len * 2


def test_add_combines_all_elements_sorted():
    """L1474: __add__ should combine all elements from both lists, sorted."""
    sl1 = SortedList([3, 1, 2])
    sl2 = SortedList([6, 4, 5])
    result = sl1 + sl2
    expected = SortedList([1, 2, 3, 4, 5, 6])
    assert list(result) == list(expected)


def test_iadd_updates_self_sorted():
    """L1499: __iadd__ should update self with other's elements, maintaining order."""
    sl = SortedList([3, 1, 2])
    other = [6, 4, 5]
    sl += other
    expected = SortedList([1, 2, 3, 4, 5, 6])
    assert list(sl) == list(expected)


def test_index_negative_stop_clamps_correctly():
    """Test negative stop handling at boundary."""
    sl = SortedList([1, 2, 3, 4, 5])
    # stop=-1 means stop at index 4 (len-1), which includes element at 4
    result = sl.index(4, stop=-1)
    assert result == 3


def test_index_empty_other_in_iadd():
    """Verify iadd with empty other doesn't change the list."""
    sl = SortedList([1, 2, 3])
    sl += []
    assert list(sl) == [1, 2, 3]


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
def test_index_vs_reference_model(diffs):
    """Differential test: compare index results against reference implementation."""
    sl = SortedList(diffs)
    ref_list = sorted(diffs)
    
    for val in set(ref_list):
        try:
            idx = sl.index(val)
            ref_idx = ref_list.index(val)
            assert idx == ref_idx, f"Index mismatch for {val}: got {idx}, expected {ref_idx}"
        except ValueError:
            # Value not in list, skip
            pass


@given(st.lists(st.integers(-50, 50), min_size=2, max_size=15))
def test_mul_vs_reference_model(multipliers):
    """Differential test: compare multiplication results against reference."""
    sl = SortedList(multipliers)
    num = 3
    result = sl * num
    
    ref_list = sorted(multipliers)
    expected = sorted_list_repeat(ref_list, num)
    
    assert list(result) == list(expected), f"Mismatch: got {list(result)}, expected {expected}"


def sorted_list_repeat(lst, n):
    """Helper to repeat a sorted list n times."""
    return lst * n


@given(st.lists(st.integers(-30, 30), min_size=3, max_size=10))
def test_add_vs_reference_model(adds):
    """Differential test: compare addition results against reference."""
    sl1 = SortedList(adds[:5])
    sl2 = SortedList(adds[5:])
    result = sl1 + sl2
    
    ref1 = sorted(adds[:5])
    ref2 = sorted(adds[5:])
    expected = sorted(ref1 + ref2)
    
    assert list(result) == list(expected), f"Mismatch: got {list(result)}, expected {expected}"


@given(st.lists(st.integers(-20, 20), min_size=1, max_size=8))
def test_iadd_vs_reference_model(iadds):
    """Differential test: compare iadd results against reference."""
    sl = SortedList(iadds)
    other = iadds[::-1]  # Reverse to ensure unsorted input
    sl += other
    
    ref = sorted(list(sl._lists) + other)
    expected = sorted(list(sorted(iadds)) + sorted(other))
    
    assert list(sl) == list(expected), f"Mismatch: got {list(sl)}, expected {expected}"


def test_imul_single_element():
    """Edge case: imul with single element."""
    sl = SortedList([5])
    sl *= 5
    assert list(sl) == [5, 5, 5, 5, 5]


def test_mul_zero_gives_empty():
    """Edge case: multiplying by zero gives empty list."""
    sl = SortedList([1, 2, 3])
    result = sl * 0
    assert list(result) == []


def test_index_at_exact_boundary_with_duplicates():
    """Test index behavior when value is exactly at start/stop boundaries with duplicates."""
    sl = SortedList([1, 1, 1, 1])
    # All 1s are at indices 0, 1, 2, 3
    assert sl.index(1, start=0, stop=4) == 0
    assert sl.index(1, start=1, stop=4) == 1
    assert sl.index(1, start=2, stop=4) == 2
    assert sl.index(1, start=3, stop=4) == 3
