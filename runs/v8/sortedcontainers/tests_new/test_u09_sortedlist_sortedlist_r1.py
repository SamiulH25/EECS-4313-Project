"""Tests for SortedList._delete and _loc focusing on boundary conditions."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
import random
from sortedcontainers import SortedList

class ReferenceSortedList:
    """A naive reference implementation for testing correctness."""

    def __init__(self, iterable=None):
        self._data = []
        if iterable is not None:
            self._data = list(iterable)

    def add(self, value):
        self._data.append(value)
        self._data.sort()

    def remove(self, value):
        self._data.remove(value)

    def __getitem__(self, index):
        return self._data[index]

    def __delitem__(self, index):
        del self._data[index]

    def __len__(self):
        return len(self._data)

    def pop(self, index=-1):
        return self._data.pop(index)

    def clear(self):
        self._data.clear()

    def count(self, value):
        return self._data.count(value)

    def bisect_left(self, value):
        return self._data.__bisect_left__(value)

    def __contains__(self, value):
        try:
            self._data.index(value)
            return True
        except ValueError:
            return False

    def __iter__(self):
        return iter(self._data)

    def __repr__(self):
        return f'RefSL({self._data!r})'

def test_delete_multiple_elements_same_value():
    """Test deletion handles duplicate values correctly."""
    sl = SortedList([1, 2, 2, 3, 2, 4])
    sl.remove(2)
    assert sl == [1, 2, 2, 3, 4], f'Expected [1, 2, 2, 3, 4], got {sl}'
    while 2 in sl:
        sl.remove(2)
    assert sl == [1, 3, 4], f'Expected [1, 3, 4], got {sl}'
