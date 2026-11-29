from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import random


def test_islice_empty_list():
    """Test islice on an empty list returns empty iterator."""
    sl = SortedList()
    it = sl.islice(0, 5)
    assert list(it) == []


def test_islice_default_args():
    """Test islice with default args returns full list."""
    sl = SortedList('abc')
    it = sl.islice()
    assert list(it) == ['a', 'b', 'c']


def test_islice_boundary_stop_equals_len():
    """Test islice when stop equals length of list (exclusive boundary)."""
    sl = SortedList('abcdef')
    # Stop at len should return up to but not including last element
    it = sl.islice(0, 6)  # 6 == len(sl)
    assert list(it) == ['a', 'b', 'c', 'd', 'e']


def test_islice_start_equals_stop():
    """Test islice when start equals stop returns empty iterator."""
    sl = SortedList('abcdef')
    it = sl.islice(3, 3)
    assert list(it) == []


def test_islice_negative_index():
    """Test islice with negative index works correctly."""
    sl = SortedList('abcdefghij')
    # -1 from end means index 9, so slice from 9 to 10 gives just 'j'
    it = sl.islice(-1, None)
    assert list(it) == ['j']


def test_islice_reverse_single_sublist():
    """Test reverse islice within a single sublist."""
    sl = SortedList('abcdefghij')
    it = sl.islice(3, 7, reverse=True)
    assert list(it) == ['f', 'e', 'd', 'c']


def test_islice_multi_sublist():
    """Test islice spanning multiple sublists in normal order."""
    sl = SortedList(range(100))
    sl._reset(5)  # Force multiple sublists
    it = sl.islice(4, 11)
    result = list(it)
    assert result == [4, 5, 6, 7, 8, 9, 10]


def test_islice_multi_sublist_reverse():
    """Test islice spanning multiple sublists in reverse order."""
    sl = SortedList(range(100))
    sl._reset(5)  # Force multiple sublists
    it = sl.islice(4, 11, reverse=True)
    result = list(it)
    assert result == [10, 9, 8, 7, 6, 5, 4]


def test_islice_max_pos_boundary():
    """Test islice when max_pos equals number of lists."""
    sl = SortedList('abcdef')
    sl._reset(2)  # Force 2 sublists: ['ab', 'cdef']
    # Requesting up to the end should include all elements
    it = sl.islice(0, 6)
    assert list(it) == ['a', 'b', 'c', 'd', 'e', 'f']


def test_islice_min_pos_greater_than_max_pos():
    """Test islice when min_pos > max_pos returns empty iterator."""
    sl = SortedList('abcdef')
    it = sl.islice(5, 3)  # Invalid range
    assert list(it) == []


@pytest.mark.parametrize("start,stop", [(0, 0), (1, 1), (2, 2), (3, 3)])
def test_islice_single_element_slice(start, stop):
    """Test islice that extracts exactly one element."""
    sl = SortedList('abcdef')
    it = sl.islice(start, stop + 1)
    assert list(it) == [sl[start]]


@given(st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=30))
def test_islice_random_values(values):
    """Randomized test for islice correctness against reference."""
    sl = SortedList(values)
    ref = list(sl)
    
    @st.composite
    def slice_params(draw):
        n = draw(st.integers(0, len(ref)))
        m = draw(st.integers(0, n + 1))
        rev = draw(st.booleans())
        return n, m, rev
    
    for start, stop, reverse in slice_params():
        result = list(sl.islice(start, stop, reverse))
        
        if reverse:
            expected_ref = list(reversed(ref[start:stop]))
        else:
            expected_ref = ref[start:stop]
        
        assert result == expected_ref, f"Failed for start={start}, stop={stop}, reverse={reverse}: got {result}, expected {expected_ref}"


def test_islice_large_list():
    """Test islice on a large list to ensure no off-by-one errors with many elements."""
    sl = SortedList(range(1000))
    it = sl.islice(995, 1000)
    assert list(it) == [995, 996, 997, 998, 999]
