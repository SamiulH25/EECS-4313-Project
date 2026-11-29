"""Tests for SortedList.count, copy, append, extend, insert, pop."""
from sortedcontainers import *  # noqa: F401,F403

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


def test_count_empty():
    """Test count on empty list returns 0."""
    sl = SortedList()
    assert sl.count(5) == 0


def test_count_single_element():
    """Test count on single element list."""
    sl = SortedList([5])
    assert sl.count(5) == 1
    assert sl.count(3) == 0


def test_count_multiple_occurrences():
    """Test count with multiple occurrences of same value."""
    sl = SortedList([1, 2, 2, 3, 3, 3, 4, 4, 4, 4])
    assert sl.count(3) == 3
    assert sl.count(4) == 4
    assert sl.count(2) == 2
    assert sl.count(1) == 1


def test_copy_preserves_order_and_values():
    """Test that copy produces an equivalent sorted list."""
    sl = SortedList([3, 1, 4, 1, 5, 9, 2, 6])
    sl_copy = sl.copy()
    assert list(sl_copy) == [1, 1, 2, 3, 4, 5, 6, 9]
    assert len(sl_copy) == len(sl)
    assert sl_copy.count(1) == sl.count(1)


def test_append_raises_not_implemented():
    """Test that append raises NotImplementedError."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.append(4)


def test_extend_raises_not_implemented():
    """Test that extend raises NotImplementedError."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.extend([4, 5, 6])


def test_insert_raises_not_implemented():
    """Test that insert raises NotImplementedError."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(NotImplementedError):
        sl.insert(1, 4)


def test_pop_default_index_returns_last():
    """Test pop() without index returns last element."""
    sl = SortedList('abcde')
    val = sl.pop()
    assert val == 'e'
    assert list(sl) == ['a', 'b', 'c', 'd']


def test_pop_negative_index_boundary():
    """Test pop(-1) and pop(-len) work correctly at boundary."""
    sl = SortedList(['a', 'b', 'c'])
    assert sl.pop(-1) == 'c'
    assert sl.pop(-1) == 'b'
    assert sl.pop(-1) == 'a'
    with pytest.raises(IndexError):
        sl.pop(-1)


def test_pop_positive_index_boundary():
    """Test pop at positive index boundaries including equal case."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    # Test index == 0 (boundary)
    assert sl.pop(0) == 'a'
    # Test index == len-1 (last element, boundary)
    assert sl.pop(4) == 'e'
    # Test index < len[0] where there are multiple lists
    large_sl = SortedList(range(1000))
    assert large_sl.pop(0) == 0
    assert large_sl.pop(999) == 999


def test_pop_middle_elements():
    """Test pop from middle of list."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    val = sl.pop(2)
    assert val == 'c'
    assert list(sl) == ['a', 'b', 'd', 'e']


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=0, max_size=15))
def test_count_consistency_with_reference(data):
    """Differential test: count should match reference implementation."""
    sl = SortedList(data)
    expected_count = data.count(max(data) if data else 0)
    # Count a value that might be in the list
    if data:
        val = data[len(data) // 2]
        assert sl.count(val) == data.count(val)


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=0, max_size=15))
def test_pop_consistency_with_reference(data):
    """Differential test: pop should match reference implementation."""
    sl = SortedList(data)
    ref_list = list(data)
    
    while sl:
        idx = len(sl) - 1 if not isinstance(sl._lists[0], tuple) or len(sl._lists[0]) == 1 else -1
        try:
            popped = sl.pop()
            ref_val = ref_list.pop()
            assert popped == ref_val
        except IndexError:
            break
    
    # Try popping by index
    temp_sl = SortedList(data)
    temp_ref = list(data)
    for i in range(len(temp_sl)):
        popped = temp_sl.pop(i)
        ref_val = temp_ref[i]
        assert popped == ref_val, f"Failed at index {i}: got {popped}, expected {ref_val}"


@given(st.lists(st.text(), min_size=0, max_size=10))
def test_pop_strings_consistency(strings):
    """Differential test: pop on strings should match reference."""
    sl = SortedList(strings)
    ref_list = list(strings)
    
    for i in range(len(sl)):
        popped = sl.pop(i)
        ref_val = ref_list[i]
        assert popped == ref_val, f"Failed at index {i}: got {repr(popped)}, expected {repr(ref_val)}"
