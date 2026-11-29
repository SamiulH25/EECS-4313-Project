from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import random

class TestSortedListIndex:

    def test_index_negative_indices(self):
        sl = SortedList(['a', 'b', 'c', 'd', 'e'])
        assert sl.index('b', start=-5, stop=-1) == 1
        assert sl.index('d', start=0, stop=-1) == 3

class TestBoundaryConditions:

    def test_index_stop_at_boundary(self):
        sl = SortedList(range(10))
        assert sl.index(5, start=0, stop=6) == 5
        assert sl.index(5, start=0, stop=5) == 5

class TestHypothesisDrivenTests:

    @given(st.lists(st.integers(min_value=-50, max_value=50), min_size=5, max_size=15))
    def test_iadd_mutates_self(self, values):
        """Test that iadd mutates the original list."""
        sl = SortedList(values)
        other = SortedList([100, 200, 300])
        sl += other
        assert all((x in sl for x in [100, 200, 300]))
        assert len(sl) == len(values) + 3

    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20))
    def test_index_with_ranges(self, values):
        """Test index with various start/stop ranges."""
        sl = SortedList(values)
        for val in values:
            idx = sl.index(val)
            for start in range(max(0, idx - 2), min(len(sl), idx + 2)):
                for stop in range(idx + 1, min(len(sl) + 1, idx + 4)):
                    try:
                        found_idx = sl.index(val, start=start, stop=stop)
                        assert found_idx == idx, f'Expected {idx}, got {found_idx}'
                    except ValueError:
                        pass
