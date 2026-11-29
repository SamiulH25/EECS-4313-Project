"""Tests for SortedList.update, __contains__, discard, remove - exposing injected bugs."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList

def ref_update(lst, iterable):
    """Reference update - just adds all items and sorts."""
    for v in iterable:
        lst.add(v)
    return lst

def ref_contains(lst, value):
    """Reference contains check."""
    return value in lst

def ref_discard(lst, value):
    """Reference discard."""
    if value in lst:
        lst.remove(value)

def ref_remove(lst, value):
    """Reference remove - raises if not found."""
    if value not in lst:
        raise ValueError(f'{value!r} not in list')
    lst.remove(value)

def test_contains_with_duplicates():
    """Contains with duplicates should return True."""
    sl = SortedList([1, 1, 1, 2, 2])
    assert 1 in sl
    assert 2 in sl

def test_discard_with_strings():
    """Discard with string values."""
    sl = SortedList(['banana', 'apple', 'cherry'])
    sl.discard('apple')
    assert 'apple' not in sl
    assert list(sl) == ['banana', 'cherry']

def test_contains_remove_consistency():
    """contains and remove should be consistent."""
    sl = SortedList([1, 2, 3, 4, 5])
    for val in range(10):
        in_before = val in sl
        if in_before:
            sl.remove(val)
            assert val not in sl
        else:
            with pytest.raises(ValueError, match='not in list'):
                sl.remove(val)
            assert val not in sl

def test_discard_after_update():
    """Discard should work correctly after update."""
    sl = SortedList([1, 2, 3])
    sl.update([4, 5, 6])
    sl.discard(3)
    assert 3 not in sl
    assert list(sl) == [1, 2, 4, 5, 6]
