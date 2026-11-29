"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class ReferenceSortedList:
    """Reference implementation for differential testing."""

    def __init__(self, iterable=None):
        self._data = sorted(iterable or [])
        self._len = len(self._data)

    def __len__(self):
        return self._len

    def bisect_left(self, value):
        import bisect
        return bisect.bisect_left(self._data, value)

    def bisect_right(self, value):
        import bisect
        return bisect.bisect_right(self._data, value)

    def irange(self, minimum=None, maximum=None, inclusive=(True, True), reverse=False):
        import bisect
        if not self._data:
            return iter([])

        def _get_min():
            if minimum is None:
                return (0, 0)
            if inclusive[0]:
                pos = bisect.bisect_left(self._data, minimum)
                return (pos, pos)
            else:
                pos = bisect.bisect_right(self._data, minimum)
                return (pos, pos)

        def _get_max():
            if maximum is None:
                return (len(self._data) - 1, len(self._data))
            if inclusive[1]:
                pos = bisect.bisect_right(self._data, maximum)
                if pos == len(self._data):
                    pos -= 1
                return (pos, pos)
            else:
                pos = bisect.bisect_left(self._data, maximum)
                if pos == len(self._data):
                    pos -= 1
                return (pos, pos)
        min_pos, min_idx = _get_min()
        max_pos, max_idx = _get_max()
        start = min_idx if min_pos == 0 else 0
        if min_pos > 0:
            start = min_idx
        end = max_idx if max_pos == len(self._data) - 1 else len(self._data)
        if max_pos < len(self._data) - 1:
            end = max_idx
        if reverse:
            return iter(reversed(self._data[start:end]))
        return iter(self._data[start:end])

    def count(self, value):
        return self._data.count(value)

    def __contains__(self, value):
        return value in self._data

    def index(self, value):
        return self._data.index(value)

    def __getitem__(self, idx):
        return self._data[idx]

def test_bisect_left_empty_list_returns_zero():
    """bisect_left on empty list should return 0, not 1."""
    sl = SortedList()
    result = sl.bisect_left(42)
    assert result == 0, f'Expected 0 for empty list, got {result}'

def test_bisect_left_empty_list_with_value():
    """bisect_left on empty list with any value should return 0."""
    sl = SortedList()
    for val in [0, -1, 100, 'a', 'z']:
        assert sl.bisect_left(val) == 0, f'Expected 0 for empty list with value {val}, got {sl.bisect_left(val)}'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
def test_bisect_left_hypothesis(data):
    """bisect_left should match reference for random data."""
    sl = SortedList(data)
    ref = ReferenceSortedList(data)
    test_values = [-200, -100, -1, 0, 1, 100, 200]
    for val in test_values:
        assert sl.bisect_left(val) == ref.bisect_left(val), f'bisect_left mismatch for data={data}, value={val}: {sl.bisect_left(val)} vs {ref.bisect_left(val)}'
