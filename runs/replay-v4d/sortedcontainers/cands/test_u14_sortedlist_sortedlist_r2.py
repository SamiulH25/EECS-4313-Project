from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


def test_count_single_value_at_boundary():
    """Test count when value exists only at the boundary of its sublist."""
    sl = SortedList([1, 2, 3])
    assert sl.count(1) == 1
    assert sl.count(2) == 1
    assert sl.count(3) == 1


def test_count_multiple_values_across_sublists():
    """Test count when values span multiple sublists."""
    sl = SortedList([1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3])
    assert sl.count(1) == 3
    assert sl.count(2) == 4
    assert sl.count(3) == 5


def test_count_empty_list():
    """Test count on empty list."""
    sl = SortedList()
    assert sl.count(1) == 0


def test_count_value_not_in_list():
    """Test count for a value not present in the list."""
    sl = SortedList([1, 2, 3])
    assert sl.count(5) == 0


def test_copy_preserves_all_properties():
    """Test that copy preserves all properties of the original list."""
    sl = SortedList([3, 1, 4, 1, 5, 9, 2, 6])
    copied = sl.copy()
    
    assert len(copied) == len(sl)
    assert list(copied) == list(sl)
    assert copied._len == sl._len
    assert copied._maxes == sl._maxes
    assert copied._lists == sl._lists


def test_pop_index_0_and_last():
    """Test pop at index 0 and -1 (last element)."""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    
    val = sl.pop(0)
    assert val == 'a'
    assert sl[0] == 'b'
    
    val = sl.pop(-1)
    assert val == 'd'
    assert sl[-1] == 'c'


def test_pop_middle_elements():
    """Test pop from middle of the list."""
    sl = SortedList(range(10))
    
    for i in range(1, 9):
        val = sl.pop(i)
        expected_val = i
        assert val == expected_val, f"Expected {expected_val}, got {val}"
    
    # After popping indices 1-8, we should have [0, 9]
    assert len(sl) == 2
    assert sl[0] == 0
    assert sl[1] == 9


def test_pop_negative_index_boundary():
    """Test pop with negative index at boundary (-len)."""
    sl = SortedList([1, 2, 3, 4, 5])
    
    # Pop -5 (first element)
    val = sl.pop(-5)
    assert val == 1
    
    # Pop -1 (last element)
    val = sl.pop(-1)
    assert val == 5


def test_pop_large_list():
    """Test pop on a large list to exercise internal logic."""
    sl = SortedList(range(10000))
    
    # Pop from beginning
    val = sl.pop(0)
    assert val == 0
    assert sl[0] == 1
    
    # Pop from end
    val = sl.pop(-1)
    assert val == 9998
    assert sl[-1] == 9997
    
    # Pop from middle
    val = sl.pop(5000)
    assert val == 5000


def test_count_with_duplicates():
    """Test count when there are many duplicates."""
    sl = SortedList([1] * 100 + [2] * 50 + [1] * 25)
    assert sl.count(1) == 125
    assert sl.count(2) == 50


def test_pop_consistency_after_operations():
    """Test that pop is consistent after various operations."""
    sl = SortedList([1, 2, 3, 4, 5])
    
    # Add some elements
    sl.add(0)
    sl.add(6)
    
    # Pop should still work correctly
    val = sl.pop(0)
    assert val == 0
    
    val = sl.pop(-1)
    assert val == 6
    
    # Verify remaining elements are correct
    assert list(sl) == [1, 2, 3, 4, 5]


@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=1, max_size=50))
def test_pop_deterministic_random_lists(data):
    """Test pop on random lists to ensure deterministic behavior."""
    sl = SortedList(data)
    ref_list = sorted(data)
    
    # Pop all elements
    result = []
    while len(sl) > 0:
        result.append(sl.pop())
    
    # Should get elements in reverse sorted order
    assert result == sorted(ref_list, reverse=True)


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=2, max_size=20))
def test_count_deterministic_random_lists(data):
    """Test count on random lists to ensure deterministic behavior."""
    sl = SortedList(data)
    
    for item in set(data):
        # Count should match reference implementation
        ref_count = data.count(item)
        assert sl.count(item) == ref_count, f"Count mismatch for {item}: expected {ref_count}, got {sl.count(item)}"
