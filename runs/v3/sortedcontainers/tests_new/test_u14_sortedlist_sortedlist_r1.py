from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
import hypothesis
from hypothesis import given, strategies as st

class RefSortedList:

    def __init__(self, iterable=None):
        self._data = sorted(iterable) if iterable else []

    def count(self, value):
        return self._data.count(value)

    def copy(self):
        return RefSortedList(self._data[:])

    def append(self, value):
        self._data.append(value)
        self._data.sort()

    def extend(self, values):
        self._data.extend(values)
        self._data.sort()

    def insert(self, index, value):
        self._data.insert(index, value)
        self._data.sort()

    def pop(self, index=-1):
        idx = len(self._data) + index if index < 0 else index
        if idx < 0 or idx >= len(self._data):
            raise IndexError('pop index out of range')
        return self._data.pop(idx)

@given(st.lists(st.integers(-50, 50), min_size=3, max_size=30))
def test_pop_boundary_indices(sl_values):
    """Test pop at exact boundary indices."""
    sl = SortedList(sl_values)
    first_val = sl.pop(0)
    assert first_val == min(sl_values)
    last_val = sl.pop()
    assert last_val == max(sl_values)
    sl = SortedList(sl_values)
    second_val = sl.pop(1)
    remaining = list(sl)
    assert second_val == min(sl_values)
