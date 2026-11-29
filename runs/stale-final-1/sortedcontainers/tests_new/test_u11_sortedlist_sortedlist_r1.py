"""Tests for SortedList __delitem__, __getitem__, __iter__, __reversed__."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList

class ReferenceSortedList:
    """Reference implementation for differential testing."""

    def __init__(self, iterable=None):
        self._data = list(iterable) if iterable else []
        self._data.sort()

    def __len__(self):
        return len(self._data)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return self._data[index]
        if index >= 0:
            if 0 <= index < len(self._data):
                return self._data[index]
            raise IndexError('list index out of range')
        if -len(self._data) <= index < 0:
            return self._data[index]
        raise IndexError('list index out of range')

    def __delitem__(self, index):
        if isinstance(index, slice):
            del self._data[index]
        else:
            if index < 0:
                index = len(self._data) + index
            if 0 <= index < len(self._data):
                del self._data[index]
            else:
                raise IndexError('list index out of range')

    def __iter__(self):
        return iter(self._data)

    def __reversed__(self):
        return reversed(self._data)

    def clear(self):
        self._data.clear()

    def _update(self, iterable):
        self._data = list(iterable)
        self._data.sort()

    def _getitem(self, index):
        if isinstance(index, slice):
            return self._data[index]
        return self._data[index]

    def _pos(self, index):
        return (0, index)

    def _delete(self, pos, idx):
        del self._data[idx]

    def _clear(self):
        self._data.clear()

    def _len(self):
        return len(self._data)

def test_delitem_slice_partial_first():
    """Test delitem with slice removing from start."""
    sl = SortedList('abcde')
    del sl[0:3]
    assert list(sl) == ['d', 'e']

def test_delitem_slice_partial_last():
    """Test delitem with slice removing to end."""
    sl = SortedList('abcde')
    del sl[2:5]
    assert list(sl) == ['a', 'b']
