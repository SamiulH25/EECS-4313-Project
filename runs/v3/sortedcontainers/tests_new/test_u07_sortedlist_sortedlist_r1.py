"""Focused pytest tests for SortedList to expose injected bugs."""
from sortedcontainers import *
import random
from hypothesis import given, strategies as st
import pytest
from sortedcontainers import SortedList

class RefSortedSet:

    def __init__(self, iterable=None):
        self._data = set()
        if iterable is not None:
            self._data.update(iterable)

    def add(self, value):
        self._data.add(value)

    def clear(self):
        self._data.clear()

    def __len__(self):
        return len(self._data)

    def count(self, value):
        return 1 if value in self._data else 0

    def __contains__(self, value):
        return value in self._data

    def __iter__(self):
        return iter(sorted(self._data))

def test_mul_creates_new_instance():
    """Test that __mul__ creates a new instance."""
    sl1 = SortedList([1, 2, 3])
    sl2 = sl1 * 2
    assert sl1 is not sl2
    assert len(sl2) == 6
    assert sl1.count(1) == 1
    assert sl2.count(1) == 2

def test_update_with_duplicates():
    """Test that update handles duplicates correctly."""
    sl = SortedList([1, 2, 3])
    sl.update([1, 2, 3])
    assert sl.count(1) == 2
    assert sl.count(2) == 2
    assert sl.count(3) == 2
    assert len(sl) == 6
