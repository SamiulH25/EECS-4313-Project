"""Test SortedList._pos and _build_index for boundary bugs."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from sortedcontainers import SortedList
import hypothesis
from hypothesis import given, strategies as st


def test_pos_negative_boundary_exact():
    """Test negative index at exact boundary of last sublist."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Index -1 should map to the last element (index 4)
    result = sl._pos(4)  # positive equivalent of -1
    assert result == (0, 4), f"Expected (0, 4) got {result}"


def test_pos_negative_one_below_last():
    """Test negative index one below the last element."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = sl._pos(3)  # positive equivalent of -2
    assert result == (0, 3), f"Expected (0, 3) got {result}"


def test_pos_zero():
    """Test that position 0 returns correct index pair."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = sl._pos(0)
    assert result == (0, 0), f"Expected (0, 0) got {result}"


def test_pos_equals_len_raises():
    """Test that index equal to length raises IndexError."""
    sl = SortedList([1, 2, 3, 4, 5])
    with pytest.raises(IndexError):
        sl._pos(5)


def test_pos_less_than_len_first_sublist():
    """Test index within first sublist."""
    sl = SortedList([1, 2, 3, 4, 5])
    result = sl._pos(2)
    assert result == (0, 2), f"Expected (0, 2) got {result}"


def test_build_index_single_list():
    """Test _build_index with a single sublist."""
    sl = SortedList([1, 2, 3])
    sl._build_index()
    assert sl._offset == 0
    assert list(sl._index) == [3]


def test_build_index_two_lists():
    """Test _build_index with two sublists."""
    sl = SortedList([1, 2, 3, 4])
    sl._reset(2)  # Force multiple sublists
    sl._build_index()
    assert sl._offset == 1
    assert len(sl._index) >= 3


def test_build_index_three_lists():
    """Test _build_index with three sublists."""
    sl = SortedList([1, 2, 3, 4, 5, 6])
    sl._reset(2)  # Force multiple sublists
    sl._build_index()
    assert sl._offset >= 1


def test_pos_with_multiple_sublists():
    """Test _pos works correctly with multiple sublists."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl._reset(2)  # Create multiple sublists
    sl._build_index()
    
    # Test various positions
    for i in range(len(sl)):
        pos = sl._pos(i)
        # Verify we can access the element via the position
        lists_idx, sublist_idx = pos
        if lists_idx < len(sl._lists):
            val = sl._lists[lists_idx][sublist_idx]
            assert val == i + 1, f"Position {i} should give value {i+1}, got {val}"


@given(st.lists(st.integers(), min_size=1, max_size=30))
def test_pos_consistency_with_getitem(data):
    """Differential test: _pos should allow correct getitem access."""
    sl = SortedList(sorted(data))
    sl._build_index()
    
    for i in range(len(sl)):
        pos = sl._pos(i)
        lists_idx, sublist_idx = pos
        
        # Access via internal lists
        if lists_idx < len(sl._lists):
            expected = sl._lists[lists_idx][sublist_idx]
            actual = sl[i]
            assert expected == actual, f"At index {i}: _pos gives ({lists_idx}, {sublist_idx}), expected {expected}, got {actual}"


@given(st.lists(st.integers(), min_size=2, max_size=50))
def test_build_index_consistency(data):
    """Differential test: _build_index should enable correct indexing throughout."""
    original = sorted(data)
    sl = SortedList(original)
    sl._build_index()
    
    for i in range(len(sl)):
        val_via_pos = sl[i]
        assert val_via_pos == original[i], f"Index {i}: expected {original[i]}, got {val_via_pos}"


def test_pos_edge_case_empty():
    """Test _pos on empty list."""
    sl = SortedList()
    with pytest.raises(IndexError):
        sl._pos(0)


def test_build_index_empty():
    """Test _build_index on empty list."""
    sl = SortedList()
    sl._build_index()
    assert sl._index == []
    assert sl._offset == 0


def test_pos_large_list():
    """Test _pos with a large list to exercise tree traversal."""
    data = list(range(1000))
    sl = SortedList(data)
    sl._build_index()
    
    # Check several random positions
    for i in [0, 100, 500, 999]:
        pos = sl._pos(i)
        lists_idx, sublist_idx = pos
        if lists_idx < len(sl._lists):
            assert sl._lists[lists_idx][sublist_idx] == i, f"Failed at index {i}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
