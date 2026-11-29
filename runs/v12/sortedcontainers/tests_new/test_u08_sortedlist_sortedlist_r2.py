"""Tests for SortedList.update, __contains__, discard, remove with focus on boundary conditions."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, settings, strategies as st

class ReferenceSortedList(list):

    def update(self, iterable):
        self.extend(sorted(iterable))

    def __contains__(self, value):
        return value in self

    def discard(self, value):
        if value in self:
            self.remove(value)

    def remove(self, value):
        if value not in self:
            raise ValueError(f'{value!r} not in list')
        self.remove(value)

def test_contains_boundary_value():
    """Test __contains__ at boundary values."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 1 in sl
    assert 5 in sl
    assert 0 not in sl
    assert 6 not in sl
    assert 3 in sl

def test_discard_member():
    """Test discard with value in list."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]

def test_discard_duplicate():
    """Test discard with duplicate values."""
    sl = SortedList([1, 2, 2, 3])
    sl.discard(2)
    assert list(sl) == [1, 2, 3]
