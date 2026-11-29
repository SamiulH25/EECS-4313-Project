"""Tests for SortedList index, __add__, __iadd__, __mul__, __imul__ focusing on risk points."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
from hypothesis import settings

def ref_index(lst, value, start=None, stop=None):
    """Reference implementation of index using standard list methods."""
    if not lst:
        raise ValueError('{0!r} is not in list'.format(value))
    if start is None:
        start = 0
    if start < 0:
        start += len(lst)
    if start < 0:
        start = 0
    if stop is None:
        stop = len(lst)
    if stop < 0:
        stop += len(lst)
    if stop > len(lst):
        stop = len(lst)
    if stop <= start:
        raise ValueError('{0!r} is not in list'.format(value))
    for i in range(start, stop):
        if lst[i] == value:
            return i
    raise ValueError('{0!r} is not in list'.format(value))

def ref_add(sl1_list, sl2_list):
    """Reference add - merge two sorted lists."""
    result = sorted(sl1_list + sl2_list)
    return result

def ref_iadd(sl_list, other_list):
    """Reference iadd - extend a sorted list with another iterable."""
    result = sorted(list(sl_list) + list(other_list))
    return result

def ref_mul(sl_list, num):
    """Reference mul - repeat sorted list contents num times."""
    result = []
    for _ in range(num):
        result.extend(sorted(sl_list))
    return sorted(result)

def ref_imul(sl_list, num):
    """Reference imul - multiply sorted list contents in place."""
    result = sorted(list(sl_list) * num)
    return sorted(result)

class TestSortedListIndex:
    """Test the index method at various boundary conditions."""

    def test_index_negative_stop_just_above_boundary(self):
        """Test negative stop one above boundary."""
        sl = SortedList('abcde')
        idx = sl.index('a', stop=-4)
        assert idx == 0
