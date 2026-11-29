from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class ReferenceSortedList(list):
    """A simple reference implementation using a plain list."""

    def __init__(self, iterable=None, key=None):
        super().__init__()
        if iterable is not None:
            for item in iterable:
                self.add(item)

    def add(self, value):
        idx = 0
        for i, existing in enumerate(self):
            if value < existing:
                break
            idx = i + 1
        self.insert(idx, value)

    def update(self, iterable):
        for val in iterable:
            self.add(val)

    def __contains__(self, value):
        return value in self

    def discard(self, value):
        try:
            self.remove(value)
        except ValueError:
            pass

    def remove(self, value):
        if value not in self:
            raise ValueError('{0!r} not in list'.format(value))
        self.remove(value)

    def bisect_left(self, value):
        import bisect
        return bisect.bisect_left(self, value)

    def bisect_right(self, value):
        import bisect
        return bisect.bisect_right(self, value)

    def count(self, value):
        return self.count(value)

    def index(self, value, start=None, stop=None):
        return self.index(value, start, stop)

    def copy(self):
        return ReferenceSortedList(self)

    def clear(self):
        super().clear()

    def pop(self, index=-1):
        return super().pop(index)

    def __delitem__(self, index):
        super().__delitem__(index)

    def __setitem__(self, index, value):
        raise NotImplementedError('Not supported')

    def __iter__(self):
        return iter(self)

    def __len__(self):
        return len(self)

    def __repr__(self):
        return 'SortedList({})'.format(super().__repr__())

@pytest.mark.parametrize('value', [-1, 0, 1, 5, 10, 100])
def test_contains_edge_values(value):
    """Test __contains__ with various edge values."""
    sl = SortedList([1, 2, 3, 4, 5])
    expected = value in [1, 2, 3, 4, 5]
    result = value in sl
    assert result == expected
