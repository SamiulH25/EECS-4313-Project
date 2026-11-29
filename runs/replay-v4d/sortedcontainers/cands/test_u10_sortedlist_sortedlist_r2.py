from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


def test_pos_negative_zero_boundary():
    """Test that negative index -1 correctly accesses last element (L659 boundary)."""
    sl = SortedList([1, 2, 3, 4, 5])
    # -1 should be valid and point to the last element
    assert sl[-1] == 5
    # Test _pos with -1
    pos = sl._pos(-1)
    assert isinstance(pos, tuple)
    list_idx, sub_idx = pos
    assert sl._lists[list_idx][sub_idx] == 5


def test_pos_negative_exceeds_last_len():
    """Test negative index that exceeds the length of the last sublist (L659 boundary)."""
    sl = SortedList([1, 2, 3, 4, 5])
    # -6 should raise IndexError as it's beyond the list bounds
    with pytest.raises(IndexError):
        sl._pos(-6)


def test_pos_negative_after_conversion_underflows():
    """Test that idx += self._len doesn't cause underflow issues (L662)."""
    sl = SortedList([])
    # Empty list, accessing any negative index should raise
    with pytest.raises(IndexError):
        sl._pos(-1)


def test_pos_first_sublist_boundary_exact():
    """Test idx == len(self._lists[0]) falls through to tree traversal (L669 boundary)."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    # First sublist has 10 elements, so index 10 should not be in first sublist
    pos = sl._pos(10)
    assert pos[0] != 0 or pos[1] >= len(sl._lists[0])


def test_build_index_empty_lists():
    """Test build_index with empty lists (edge case for L733)."""
    sl = SortedList()
    sl._build_index()
    assert hasattr(sl, '_index')
    assert hasattr(sl, '_offset')


def test_build_index_single_list_one_element():
    """Test build_index when there's only one list with one element."""
    sl = SortedList([1])
    sl._build_index()
    # Should handle single element case properly
    assert len(sl._lists) == 1


def test_build_index_two_lists_both_even_length():
    """Test build_index with two lists where both have even lengths (L742 parity check)."""
    sl = SortedList([1, 2, 3, 4, 5, 6])
    sl._build_index()
    # Check that index is built correctly
    assert len(sl._index) > 0
    assert sl._offset >= 0


def test_build_index_three_lists_mixed_parity():
    """Test build_index with three lists of mixed lengths (L742 odd/even handling)."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9])
    sl._build_index()
    assert len(sl._index) > 0


def test_pos_with_tree_traversal_multiple_levels():
    """Test _pos works correctly when tree traversal is needed (L681 boundary)."""
    sl = SortedList(range(100))
    # Access various positions to ensure tree traversal works
    for i in [10, 50, 99]:
        pos = sl._pos(i)
        val = sl[pos[0]][pos[1]]
        assert val == i


def test_pos_large_values_near_boundary():
    """Test _pos near the end of the list (L666 boundary)."""
    sl = SortedList(range(1000))
    # Test position exactly at len - 1
    pos = sl._pos(999)
    val = sl[pos[0]][pos[1]]
    assert val == 999
    # Test position at len (should raise)
    with pytest.raises(IndexError):
        sl._pos(1000)


@given(st.lists(st.integers(), min_size=1, max_size=20))
def test_pos_consistency_random_lists(data):
    """Random test to verify _pos returns correct values (L684 comparison)."""
    sl = SortedList(data)
    for i in range(len(sl)):
        pos = sl._pos(i)
        val = sl[pos[0]][pos[1]]
        assert val == sl[i], f"Position {i} mismatch: got {val}, expected {sl[i]}"


@given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=30))
def test_build_index_consistency_random(data):
    """Random test to verify _build_index produces consistent results."""
    sl = SortedList(data)
    sl._build_index()
    
    # Verify we can access all elements via _pos
    for i in range(len(sl)):
        pos = sl._pos(i)
        assert sl[pos[0]][pos[1]] == sl[i]
    
    # Verify len matches
    assert len(sl) == sum(len(lst) for lst in sl._lists)


def test_pos_negative_boundary_at_equal_len():
    """Test negative index equal to last_len (L659 off-by-one)."""
    sl = SortedList([1, 2, 3, 4, 5])
    last_len = len(sl._lists[-1])
    
    # -last_len should be valid (first element from end)
    pos = sl._pos(-last_len)
    val = sl[pos[0]][pos[1]]
    assert val == 1
    
    # -(last_len + 1) should be invalid
    with pytest.raises(IndexError):
        sl._pos(-(last_len + 1))


def test_pos_offset_calculation_correctness():
    """Test that offset calculation in _pos is correct (L692)."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl._build_index()
    
    # Get a position and verify offset is used correctly
    pos = sl._pos(5)
    list_idx, sub_idx = pos
    
    # Verify the value at this position
    assert sl._lists[list_idx][sub_idx] == sl[5]


def test_build_index_rebuild_after_modifications():
    """Test that _build_index works after list modifications."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl._build_index()
    
    # Modify the list
    sl.add(0)
    sl.remove(5)
    
    # Rebuild index and verify consistency
    sl._build_index()
    for i in range(len(sl)):
        pos = sl._pos(i)
        assert sl[pos[0]][pos[1]] == sl[i]
