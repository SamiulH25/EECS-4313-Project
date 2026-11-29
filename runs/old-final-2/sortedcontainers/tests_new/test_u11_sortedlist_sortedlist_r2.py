"""Tests for SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class ReferenceSortedList:
    """Reference implementation using plain list."""

    def __init__(self, iterable=None):
        self._data = list(iterable) if iterable else []

    def __getitem__(self, index):
        return self._data[index]

    def __delitem__(self, index):
        if isinstance(index, slice):
            del self._data[index]
        else:
            del self._data[index]

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

    def clear(self):
        self._data.clear()

    def update(self, iterable):
        self._data.extend(iterable)

    def add(self, value):
        self._data.append(value)

    def _len(self):
        return len(self._data)

def test_delitem_optimization_threshold_boundary():
    """Test __delitem__ at the optimization threshold boundary (line 791)."""
    sl = SortedList(range(100))
    ref = ReferenceSortedList(range(100))
    for size in [10, 50, 100]:
        start = 0
        stop = size
        del sl[start:stop]
        del ref[start:stop]
        assert list(sl) == list(ref), f'Size {size}: Expected {list(ref)}, got {list(sl)}'
