import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_pos_boundary_at_left_child():
    """Test that idx == index_child correctly goes right (not left)."""
    sl = SortedList([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
    pos, sub_idx = sl._pos(5)
    assert pos == 1
    assert sub_idx == 0

def test_pos_boundary_at_right_child():
    """Test that idx == index_child of right child is handled correctly."""
    sl = SortedList([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14])
    pos, sub_idx = sl._pos(14)
    assert pos == 2
    assert sub_idx == 3

def test_pos_negative_one_past_length():
    """Test negative index one past last list length."""
    sl = SortedList(['a', 'b', 'c'])
    val = sl[-4]
    assert val == 'b'

def test_pos_two_sublists_boundary():
    """Test boundary between two sublists."""
    sl = SortedList(list(range(10)) + list(range(10, 20)))
    val = sl[9]
    assert val == 9
    pos, sub_idx = sl._pos(10)
    assert pos == 1
    assert sub_idx == 0

def test_build_index_four_lists():
    """Test build index with four lists (even number)."""
    sl = SortedList()
    for i in range(10):
        sl.add(i)
    sl._expand(5)
    sl._build_index()
    assert sl._index is not None
    assert sl._offset is not None

def test_build_index_after_multiple_expands():
    """Test build index after multiple expand operations."""
    sl = SortedList()
    for i in range(50):
        sl.add(i)
    sl._expand(25)
    sl._expand(12)
    sl._build_index()
    assert sl._index is not None
    assert sl._offset is not None
    for i in range(len(sl)):
        val = sl[i]
        pos, sub_idx = sl._pos(i)
        assert sl._lists[pos][sub_idx] == val

def test_pos_large_single_list():
    """Test with a very large single list."""
    sl = SortedList(range(10000))
    assert sl._offset == 0
    assert len(sl._lists) == 1
    for i in [0, 1, 5000, 9999]:
        pos, sub_idx = sl._pos(i)
        assert pos == 0
        assert sub_idx == i
        assert sl._lists[pos][sub_idx] == sl[i]

def test_pos_mixed_sizes_lists():
    """Test with lists of very different sizes."""
    sl = SortedList()
    sl.extend([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
    sl.extend([10, 11, 12, 13, 14])
    sl._build_index()
    for i in range(len(sl)):
        pos, sub_idx = sl._pos(i)
        assert sl._lists[pos][sub_idx] == sl[i]
