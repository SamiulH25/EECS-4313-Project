"""Tests for SortedList.index, __add__, __iadd__, __mul__, __imul__"""
from sortedcontainers import *
import random
from hypothesis import given, strategies as st
import pytest
from sortedcontainers import SortedList

def ref_index(lst, value, start=None, stop=None):
    """Reference implementation of index method."""
    if not lst:
        raise ValueError('{0!r} is not in list'.format(value))
    if start is None:
        start = 0
    if start < 0:
        start = max(0, len(lst) + start)
    if stop is None:
        stop = len(lst)
    if stop < 0:
        stop = max(0, len(lst) + stop)
    if stop > len(lst):
        stop = len(lst)
    if stop <= start:
        raise ValueError('{0!r} is not in list'.format(value))
    for i in range(start, stop):
        if lst[i] == value:
            return i
    raise ValueError('{0!r} is not in list'.format(value))

def ref_add(sl1, sl2):
    """Reference implementation of __add__."""
    result = list(sl1)
    result.extend(sl2)
    return sorted(result)

def ref_iadd(sl, other):
    """Reference implementation of __iadd__."""
    result = list(sl)
    result.extend(other)
    return sorted(result)

def ref_mul(sl, num):
    """Reference implementation of __mul__."""
    result = []
    for _ in range(num):
        result.extend(sl)
    return sorted(result)

def ref_imul(sl, num):
    """Reference implementation of __imul__."""
    result = list(sl)
    result = sorted(result * num)
    return result

def prop_index_empty_list(r):
    """Empty list should raise ValueError for index()."""
    sl = SortedList()
    with pytest.raises(ValueError):
        sl.index('x')

def prop_index_value_not_found(r):
    """Index of value not in list should raise ValueError."""
    sl = SortedList('abc')
    with pytest.raises(ValueError):
        sl.index('z')

def prop_index_basic(r):
    """Basic index lookup works correctly."""
    sl = SortedList('abcde')
    assert sl.index('a') == 0
    assert sl.index('c') == 2
    assert sl.index('e') == 4

def prop_index_start_stop_defaults(r):
    """Default start/stop work correctly."""
    sl = SortedList('abcde')
    assert sl.index('c', None, None) == 2
    assert sl.index('c', 0, None) == 2
    assert sl.index('c', None, 5) == 2

def prop_index_start_stop_explicit(r):
    """Explicit start/stop work correctly."""
    sl = SortedList('abcde')
    assert sl.index('c', 1, 5) == 2
    assert sl.index('c', 0, 3) == 2

def prop_index_negative_start(r):
    """Negative start index works correctly."""
    sl = SortedList('abcde')
    assert sl.index('c', -3, None) == 2
    assert sl.index('c', -5, None) == 2
    assert sl.index('c', -2, None) == ValueError

def prop_index_negative_stop(r):
    """Negative stop index works correctly."""
    sl = SortedList('abcde')
    assert sl.index('c', None, -2) == 2
    assert sl.index('c', None, -1) == ValueError

def prop_index_boundary_stop(r):
    """Stop at boundary (stop == start) raises ValueError."""
    sl = SortedList('abcde')
    with pytest.raises(ValueError):
        sl.index('c', 2, 2)

def prop_index_boundary_stop_one_past(r):
    """Stop one past start works correctly."""
    sl = SortedList('abcde')
    assert sl.index('c', 2, 3) == 2

def prop_index_boundary_stop_one_before(r):
    """Stop one before start raises ValueError."""
    sl = SortedList('abcde')
    with pytest.raises(ValueError):
        sl.index('c', 3, 2)

def prop_index_duplicates(r):
    """Index returns first occurrence for duplicates."""
    sl = SortedList(['a', 'a', 'a', 'b', 'b'])
    assert sl.index('a') == 0
    assert sl.index('b') == 3

def prop_index_duplicates_with_start(r):
    """Index with start returns first occurrence in range."""
    sl = SortedList(['a', 'a', 'a', 'b', 'b'])
    assert sl.index('a', 1, 5) == 1
    assert sl.index('a', 2, 5) == 2

def prop_index_duplicates_with_stop(r):
    """Index with stop excludes stop position."""
    sl = SortedList(['a', 'a', 'a', 'b', 'b'])
    assert sl.index('a', None, 3) == 0
    assert sl.index('a', None, 4) == 0

def prop_index_duplicates_with_both(r):
    """Index with both start and stop works correctly."""
    sl = SortedList(['a', 'a', 'a', 'b', 'b'])
    assert sl.index('a', 0, 5) == 0
    assert sl.index('a', 1, 5) == 1
    assert sl.index('a', 2, 5) == 2
    assert sl.index('a', 3, 5) == ValueError

def prop_index_one_element_list(r):
    """Index on one-element list works correctly."""
    sl = SortedList(['x'])
    assert sl.index('x') == 0
    with pytest.raises(ValueError):
        sl.index('y')

def prop_index_one_element_with_bounds(r):
    """Index on one-element list with bounds works correctly."""
    sl = SortedList(['x'])
    assert sl.index('x', 0, 1) == 0
    assert sl.index('x', 0, 0) == ValueError

def prop_index_large_list(r):
    """Index on large list works correctly."""
    sl = SortedList(range(10000))
    assert sl.index(5000) == 5000
    assert sl.index(0, 0, 1000) == 0
    assert sl.index(9999, 5000, 10000) == 9999

def prop_index_negative_indices_boundary(r):
    """Negative indices at boundary work correctly."""
    sl = SortedList('abcde')
    assert sl.index('a', -5, None) == 0
    assert sl.index('e', None, -1) == ValueError
    assert sl.index('e', None, -5) == 4

def prop_index_equals_len(r):
    """Index with stop == len works correctly."""
    sl = SortedList('abcde')
    assert sl.index('e', None, 5) == 4

def prop_add_empty_lists(r):
    """Add of empty lists works correctly."""
    sl1 = SortedList()
    sl2 = SortedList()
    result = sl1 + sl2
    assert result == SortedList()

def prop_add_with_strings(r):
    """Add with strings works correctly."""
    sl1 = SortedList('bat')
    sl2 = SortedList('cat')
    result = sl1 + sl2
    assert result == SortedList(['a', 'a', 'b', 'c', 't', 't'])

def prop_add_with_duplicates(r):
    """Add preserves duplicates correctly."""
    sl1 = SortedList([1, 2, 3])
    sl2 = SortedList([3, 4, 5])
    result = sl1 + sl2
    assert result == SortedList([1, 2, 3, 3, 4, 5])

def prop_add_with_unsorted(r):
    """Add with unsorted other works correctly."""
    sl1 = SortedList([1, 2, 3])
    sl2 = SortedList([5, 1, 3])
    result = sl1 + sl2
    assert result == SortedList([1, 1, 2, 3, 3, 5])

def prop_iadd_empty(r):
    """Iadd with empty works correctly."""
    sl = SortedList([1, 2, 3])
    sl += SortedList()
    assert list(sl) == [1, 2, 3]

def prop_iadd_with_strings(r):
    """Iadd with strings works correctly."""
    sl = SortedList('bat')
    sl += 'cat'
    assert list(sl) == ['a', 'a', 'b', 'c', 't', 't']

def prop_iadd_inplace(r):
    """Iadd returns self."""
    sl = SortedList([1, 2, 3])
    other = SortedList([4, 5])
    result = sl.__iadd__(other)
    assert result is sl

def prop_mul_empty(r):
    """Mul of empty list works correctly."""
    sl = SortedList()
    result = sl * 3
    assert result == SortedList()

def prop_mul_with_strings(r):
    """Mul with strings works correctly."""
    sl = SortedList('abc')
    result = sl * 3
    assert result == SortedList(['a', 'a', 'a', 'b', 'b', 'b', 'c', 'c', 'c'])

def prop_mul_with_duplicates(r):
    """Mul preserves duplicates correctly."""
    sl = SortedList([1, 2, 3])
    result = sl * 2
    assert result == SortedList([1, 1, 2, 2, 3, 3])

def prop_mul_zero(r):
    """Mul with zero returns empty list."""
    sl = SortedList([1, 2, 3])
    result = sl * 0
    assert result == SortedList()

def prop_mul_one(r):
    """Mul with one returns same list."""
    sl = SortedList([1, 2, 3])
    result = sl * 1
    assert result == SortedList([1, 2, 3])

def prop_imul_empty(r):
    """Imul of empty list works correctly."""
    sl = SortedList()
    sl *= 3
    assert list(sl) == []

def prop_imul_with_strings(r):
    """Imul with strings works correctly."""
    sl = SortedList('abc')
    sl *= 3
    assert list(sl) == ['a', 'a', 'a', 'b', 'b', 'b', 'c', 'c', 'c']

def prop_imul_inplace(r):
    """Imul returns self."""
    sl = SortedList([1, 2, 3])
    result = sl.__imul__(2)
    assert result is sl

def prop_imul_large(r):
    """Imul with large number works correctly."""
    sl = SortedList([1, 2, 3])
    sl *= 10
    assert len(sl) == 30
    assert sl[0] == 1
    assert sl[-1] == 3

def prop_index_equals_len_boundary(r):
    """Index with stop == len works correctly."""
    sl = SortedList('abcde')
    assert sl.index('e', None, 5) == 4
    assert sl.index('e', None, 6) == 4

def prop_index_start_equals_len(r):
    """Index with start == len raises ValueError."""
    sl = SortedList('abcde')
    with pytest.raises(ValueError):
        sl.index('x', 5, 6)

def prop_index_negative_start_equals_len(r):
    """Index with negative start equals len works correctly."""
    sl = SortedList('abcde')
    assert sl.index('a', -5, None) == 0

def prop_index_negative_start_equals_len_2(r):
    """Index with negative start equals len - 1 works correctly."""
    sl = SortedList('abcde')
    assert sl.index('b', -4, None) == 1

def prop_index_negative_stop_equals_len(r):
    """Index with negative stop equals len works correctly."""
    sl = SortedList('abcde')
    with pytest.raises(ValueError):
        sl.index('x', None, -5)

def prop_index_negative_stop_equals_len_1(r):
    """Index with negative stop equals len - 1 works correctly."""
    sl = SortedList('abcde')
    assert sl.index('a', None, -4) == 0

def prop_index_all_duplicates(r):
    """Index with all same values works correctly."""
    sl = SortedList(['x', 'x', 'x', 'x', 'x'])
    assert sl.index('x') == 0
    assert sl.index('x', 2, 5) == 2

def prop_index_all_duplicates_with_bounds(r):
    """Index with all same values and bounds works correctly."""
    sl = SortedList(['x', 'x', 'x', 'x', 'x'])
    assert sl.index('x', 0, 3) == 0
    assert sl.index('x', 1, 4) == 1
    assert sl.index('x', 2, 5) == 2
    assert sl.index('x', 3, 5) == 3

def test_index_negative_stop_equals_len_1():
    """Test index with negative stop equals len - 1."""
    sl = SortedList('abcde')
    assert sl.index('a', None, -4) == 0

def test_index_negative_stop_equals_len_1():
    """Test index with negative stop equals len - 1."""
    sl = SortedList('abcde')
    assert sl.index('a', None, -4) == 0
