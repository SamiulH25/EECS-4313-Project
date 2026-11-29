from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, settings, strategies as st
from itertools import chain
import random

class ReferenceSortedList:

    def __init__(self, iterable=None):
        self._data = sorted(list(iterable) if iterable else [])

    def update(self, iterable):
        self._data = sorted(self._data + list(iterable))

    def __contains__(self, value):
        return value in self._data

    def discard(self, value):
        if value in self._data:
            self._data.remove(value)

    def remove(self, value):
        if value not in self._data:
            raise ValueError(f'{value!r} not in list')
        self._data.remove(value)

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data)

    def __getitem__(self, index):
        return self._data[index]

    def __eq__(self, other):
        return list(self) == list(other)

def test_contains_exact_value():
    """Test __contains__ with exact value match."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 3 in sl
    assert 1 in sl
    assert 5 in sl

def test_discard_exact_value():
    """Test discard with exact value."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]

@given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20))
@settings(max_examples=50)
def test_contains_differential_random(sl: list):
    """Differential test for __contains__ with random inputs."""
    ref = ReferenceSortedList(sl)
    sl = SortedList(sl)
    for value in sl:
        assert (value in sl) == (value in ref)

@given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20))
@settings(max_examples=50)
def test_discard_differential_random(sl: list):
    """Differential test for discard with random inputs."""
    ref = ReferenceSortedList(sl)
    sl = SortedList(sl)
    for value in list(sl):
        sl.discard(value)
        ref.discard(value)
    assert list(sl) == list(ref)
