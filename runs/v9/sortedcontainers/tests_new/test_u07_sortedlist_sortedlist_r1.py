from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class ReferenceSortedSet:
    """Simple reference implementation for testing."""

    def __init__(self, iterable=None):
        self._data = set()
        if iterable is not None:
            self.update(iterable)

    def add(self, value):
        self._data.add(value)

    def clear(self):
        self._data.clear()

    def __contains__(self, value):
        return value in self._data

    def count(self, value):
        return 1 if value in self._data else 0

    def __iter__(self):
        return iter(self._data)

    def update(self, iterable):
        self._data.update(iterable)

    def __len__(self):
        return len(self._data)

@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=0, max_size=30))
def test_differential_contains_operations(data):
    sl = SortedList(data)
    ref = ReferenceSortedSet(data)
    for item in data:
        in_sl = item in sl
        in_ref = item in ref
        assert in_sl == in_ref, f'Item {item}: sl={in_sl}, ref={in_ref}'
