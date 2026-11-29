from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestSortedListBisect:

    def test_bisect_left_empty_list(self):
        """Test bisect_left on empty list (L1186 risk point)"""
        sl = SortedList()
        assert sl.bisect_left(1) == 0

class TestSortedListBisectHypothesis:

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_bisect_left_hypothesis(self, lst):
        """Hypothesis test for bisect_left"""
        sl = SortedList(lst)
        for val in range(-101, 101):
            idx = sl.bisect_left(val)
            assert 0 <= idx <= len(sl), f'bisect_left({val})={idx} out of bounds for list of length {len(sl)}'
            if idx < len(sl):
                assert sl[idx] >= val, f'sl[{idx}]={sl[idx]} < val={val}'
            if idx > 0:
                assert sl[idx - 1] < val, f'sl[{idx - 1}]={sl[idx - 1]} >= val={val}'
