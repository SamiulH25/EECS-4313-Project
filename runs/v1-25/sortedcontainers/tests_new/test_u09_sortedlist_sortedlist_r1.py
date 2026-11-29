from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class ModelSortedList(list):
    """Reference model that behaves like a regular sorted list."""

    def __init__(self, iterable=None):
        super().__init__()
        if iterable is not None:
            self.extend(iterable)

    def remove(self, value):
        try:
            super().remove(value)
        except ValueError:
            raise ValueError(f'{value} is not in list')

    def pop(self, index=-1):
        return super().pop(index)

    def clear(self):
        super().clear()

    def copy(self):
        return self[:]

def test_delete_all_elements_sequentially():
    sl = SortedList(range(5))
    for i in range(len(sl)):
        del sl[i]
    assert sl == []
