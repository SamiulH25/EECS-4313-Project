from sortedcontainers import *
from sortedcontainers import SortedList, SortedKeyList
import pytest
from hypothesis import given, strategies as st
import random

class RefSortedList:

    def __init__(self, iterable=None):
        self._data = list(iterable) if iterable else []
        self._data.sort()

    def add(self, value):
        import bisect
        pos = bisect.bisect_right(self._data, value)
        self._data.insert(pos, value)

    def clear(self):
        self._data.clear()

    def __len__(self):
        return len(self._data)

    def __getitem__(self, index):
        return self._data[index]

    def __iter__(self):
        return iter(self._data)

    def count(self, value):
        return self._data.count(value)

    def pop(self, index=-1):
        return self._data.pop(index)

    def __repr__(self):
        return f'RefSortedList({self._data!r})'

def test_add_repeated_values():
    sl = SortedList()
    sl.add(5)
    sl.add(5)
    sl.add(5)
    assert list(sl) == [5, 5, 5]
    assert sl.count(5) == 3
