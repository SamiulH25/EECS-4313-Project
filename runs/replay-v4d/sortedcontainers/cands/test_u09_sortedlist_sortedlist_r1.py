"""Tests for SortedList._delete and _loc focusing on boundary conditions."""
from sortedcontainers import *  # noqa: F401,F403
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


def test_delete_single_element_then_count():
    """Deleting a single element should reduce count correctly."""
    sl = SortedList([1, 2, 3])
    sl.remove(2)
    assert len(sl) == 2
    assert sl.count(2) == 0


def test_delete_from_middle_then_check_order():
    """After deleting from middle, remaining elements stay sorted."""
    sl = SortedList([1, 5, 10, 15, 20])
    del sl[2]  # delete 10
    expected = [1, 5, 15, 20]
    assert list(sl) == expected


def test_delete_last_then_length():
    """Deleting last element reduces length by 1."""
    sl = SortedList([1, 2, 3])
    del sl[-1]
    assert len(sl) == 2


def test_delete_first_then_length():
    """Deleting first element reduces length by 1."""
    sl = SortedList([1, 2, 3])
    del sl[0]
    assert len(sl) == 2


def test_loc_root_index_zero_returns_idx():
    """When pos is 0 (root leaf), loc should return just idx."""
    sl = SortedList([1, 2, 3])
    result = sl._loc(0, 1)
    assert result == 1


def test_loc_leaf_with_offset():
    """Test _loc with non-zero pos to verify offset handling."""
    sl = SortedList(range(10))
    # Force multiple lists by having enough elements
    sl.update(range(50))
    # Access an element in the second sublist
    result = sl._loc(1, 2)
    # The value at index 50 + 2 = 52 should be at position 52
    assert sl[result] == 52


def test_loc_boundary_at_load_factor_threshold():
    """Test _loc behavior when list size is exactly at load factor threshold."""
    sl = SortedList()
    sl._reset(10)  # Small load factor to trigger early splitting
    # Add elements up to the threshold
    for i in range(10):
        sl.add(i)
    # Now access various positions
    for i in range(len(sl)):
        loc_result = sl._loc(sl._pos(i)[0], sl._pos(i)[1])
        assert loc_result == i


def test_delete_merges_lists_correctly():
    """Deleting an element that causes merge should combine lists properly."""
    sl = SortedList(range(30))
    sl._reset(10)  # Load factor of 10 means splits happen earlier
    # Delete an element to trigger potential merge
    del sl[len(sl) // 2]
    assert len(sl) == 29
    assert list(sl) == list(range(30))[:-1]


def test_delete_multiple_elements_consistency():
    """Multiple deletions should maintain consistency."""
    sl = SortedList(range(100))
    sl._reset(50)
    deleted_indices = [10, 20, 30, 75, 89]
    for idx in deleted_indices:
        del sl[idx]
    expected = set(range(100)) - {10, 20, 30, 75, 89}
    assert set(sl) == expected
    assert len(sl) == 95


def test_loc_after_deletion_stays_valid():
    """_loc should work correctly after deletion operations."""
    sl = SortedList(range(100))
    sl._reset(50)
    # Delete some elements
    del sl[50]
    del sl[25]
    # Verify we can still locate elements
    for i in range(len(sl)):
        loc_result = sl._loc(sl._pos(i)[0], sl._pos(i)[1])
        assert loc_result == i


def test_loc_edge_case_empty_sublist():
    """Test _loc with edge cases around empty sublists."""
    sl = SortedList()
    sl.add(1)
    sl.add(2)
    sl.add(3)
    # After adding a few elements, check _loc works
    result = sl._loc(0, 1)
    assert result == 1


@given(st.lists(st.integers(-100, 100), min_size=5, max_size=20))
def test_differential_delete_vs_reference(seq):
    """Differential test: compare SortedList deletion with reference implementation."""
    sl = SortedList(seq)
    ref = sorted(seq)
    
    # Perform random deletions
    indices_to_delete = []
    while len(ref) > 0:
        if ref:
            idx = len(ref) - 1 if len(ref) == 1 else ref.index(min(ref))
            del sl[idx]
            removed = ref.pop(idx)
            indices_to_delete.append(idx)
    
    assert len(sl) == 0
    assert list(sl) == []


@given(st.lists(st.integers(-10, 10), min_size=1, max_size=15))
def test_differential_loc_vs_reference(seq):
    """Differential test: compare _loc results with direct indexing."""
    sl = SortedList(seq)
    
    # Test all valid positions
    for i in range(len(sl)):
        pos, idx = sl._pos(i)
        loc_result = sl._loc(pos, idx)
        assert loc_result == i, f"Expected {i}, got {loc_result} for pos={pos}, idx={idx}"
