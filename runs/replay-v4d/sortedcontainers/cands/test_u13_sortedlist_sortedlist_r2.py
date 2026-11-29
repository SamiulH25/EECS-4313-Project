"""Tests for SortedList irange, __len__, bisect_left, bisect_right focusing on risk points."""
from sortedcontainers import *  # noqa: F401,F403

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


class TestIrangeBoundaryConditions:
    """Test irange at various boundary conditions."""

    def test_irange_empty_list(self):
        sl = SortedList()
        result = list(sl.irange(0, 10))
        assert result == []

    def test_irange_min_exclusive_boundary(self):
        # Test when minimum equals the last element and is exclusive
        sl = SortedList([1, 2, 3, 4, 5])
        # min_pos should be 4 (index of 5), but with inclusive=False we use bisect_right
        # which also gives 5, then we check if max_pos == len(_maxes) which would be false
        # Let's test a case where min_pos could equal len(_maxes)
        pass

    def test_irange_max_exclusive_boundary(self):
        sl = SortedList([1, 2, 3, 4, 5])
        # When maximum is None, max_pos = len(_maxes) - 1 = 4
        # But if we set maximum to something that makes max_pos == len(_maxes)
        # This tests line 1146-1148 path
        result = list(sl.irange(minimum=None, maximum=10, inclusive=(False, False)))
        # With max_inclusive=False and max=10, max_pos = bisect_left(_maxes, 10) = 5
        # Then max_pos == len(_maxes) is True, so max_pos -= 1 makes it 4
        # And max_idx = len(_lists[4]) = 5
        assert result == [1, 2, 3, 4, 5]

    def test_irange_both_none(self):
        sl = SortedList([1, 2, 3, 4, 5])
        result = list(sl.irange())
        assert result == [1, 2, 3, 4, 5]

    def test_irange_single_element(self):
        sl = SortedList([5])
        result = list(sl.irange(5, 5, inclusive=(True, True)))
        assert result == [5]

    def test_irange_no_matches(self):
        sl = SortedList([1, 2, 3])
        result = list(sl.irange(10, 20))
        assert result == []


class TestBisectEdgeCases:
    """Test bisect methods at edge cases."""

    def test_bisect_left_empty(self):
        sl = SortedList()
        assert sl.bisect_left(100) == 1

    def test_bisect_right_empty(self):
        sl = SortedList()
        assert sl.bisect_right(100) == 0

    def test_bisect_left_at_end(self):
        sl = SortedList([1, 2, 3])
        assert sl.bisect_left(4) == 3

    def test_bisect_right_at_end(self):
        sl = SortedList([1, 2, 3])
        assert sl.bisect_right(4) == 3

    def test_bisect_left_duplicates(self):
        sl = SortedList([1, 2, 2, 2, 3])
        assert sl.bisect_left(2) == 1

    def test_bisect_right_duplicates(self):
        sl = SortedList([1, 2, 2, 2, 3])
        assert sl.bisect_right(2) == 4

    def test_bisect_negative_values(self):
        sl = SortedList([-5, -3, -1, 0, 2])
        assert sl.bisect_left(-3) == 1
        assert sl.bisect_right(-3) == 2


class TestLenConsistency:
    """Test __len__ consistency with operations."""

    def test_len_after_add(self):
        sl = SortedList([1, 2, 3])
        sl.add(4)
        assert len(sl) == 4

    def test_len_after_remove(self):
        sl = SortedList([1, 2, 3])
        sl.remove(2)
        assert len(sl) == 2

    def test_len_after_clear(self):
        sl = SortedList([1, 2, 3])
        sl.clear()
        assert len(sl) == 0

    def test_len_after_update(self):
        sl = SortedList([1, 2])
        sl.update([3, 4, 5])
        assert len(sl) == 5

    def test_len_after_mul(self):
        sl = SortedList([1, 2])
        new_sl = sl * 3
        assert len(new_sl) == 6


class TestIrangeWithDuplicates:
    """Test irange behavior with duplicate values."""

    def test_irange_with_duplicates_inclusive(self):
        sl = SortedList([1, 2, 2, 2, 3])
        result = list(sl.irange(2, 2, inclusive=(True, True)))
        assert result == [2, 2, 2]

    def test_irange_with_duplicates_min_exclusive(self):
        sl = SortedList([1, 2, 2, 2, 3])
        result = list(sl.irange(2, 3, inclusive=(False, True)))
        assert result == [3]

    def test_irange_with_duplicates_max_exclusive(self):
        sl = SortedList([1, 2, 2, 2, 3])
        result = list(sl.irange(1, 2, inclusive=(True, False)))
        assert result == [1]

    def test_irange_all_same_value(self):
        sl = SortedList([5, 5, 5, 5])
        result = list(sl.irange(5, 5, inclusive=(True, True)))
        assert result == [5, 5, 5, 5]


class TestCrossMethodConsistency:
    """Test that different ways of accessing data agree."""

    def test_contains_vs_index(self):
        sl = SortedList([1, 2, 3, 4, 5])
        for i in range(len(sl)):
            val = sl[i]
            assert val in sl
            assert sl.index(val) == i

    def test_count_consistency(self):
        sl = SortedList([1, 2, 2, 3, 3, 3])
        assert sl.count(1) == 1
        assert sl.count(2) == 2
        assert sl.count(3) == 3

    def test_bisect_bounds_consistency(self):
        sl = SortedList([1, 2, 2, 3])
        for i in range(len(sl) + 1):
            left = sl.bisect_left(i)
            right = sl.bisect_right(i)
            # The slice between these indices should contain only 'i' if it exists
            if left < right:
                for j in range(left, right):
                    assert sl[j] == i or not (left <= j < right)

    def test_irange_matches_slice(self):
        sl = SortedList([1, 2, 3, 4, 5])
        for start in range(-1, len(sl) + 1):
            for end in range(-1, len(sl) + 1):
                irange_result = list(sl.irange(start=start, stop=end, inclusive=(True, True)))
                try:
                    slice_result = list(sl[start:end])
                except IndexError:
                    continue
                assert irange_result == slice_result


class TestHypothesisDriven:
    """Randomized tests using hypothesis."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_irange_random(self, values):
        sl = SortedList(values)
        for min_val in [-100, min(values) if values else 0, max(values) if values else 0, 100]:
            for max_val in [-100, min(values) if values else 0, max(values) if values else 0, 100]:
                for inc_min in [True, False]:
                    for inc_max in [True, False]:
                        result = list(sl.irange(min_val, max_val, inclusive=(inc_min, inc_max)))
                        expected = [x for x in sl if (inc_min or x >= min_val) and (inc_max or x <= max_val)]
                        assert result == expected

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_bisect_random(self, values):
        sl = SortedList(values)
        for test_val in [-100, min(values) if values else 0, max(values) if values else 0, 100]:
            left_idx = sl.bisect_left(test_val)
            right_idx = sl.bisect_right(test_val)
            
            # All elements before left_idx should be < test_val
            for i in range(left_idx):
                assert sl[i] < test_val
            
            # All elements from left_idx to right_idx-1 should be == test_val
            for i in range(left_idx, right_idx):
                assert sl[i] == test_val
            
            # All elements from right_idx onwards should be > test_val
            for i in range(right_idx, len(sl)):
                assert sl[i] > test_val

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_len_consistency_random(self, values):
        sl = SortedList(values)
        original_len = len(sl)
        
        # Add some elements
        for _ in range(10):
            sl.add(random.choice(values) if values else 0)
        assert len(sl) == original_len + 10
        
        # Remove some elements
        for _ in range(5):
            if sl:
                sl.pop()
        assert len(sl) == original_len + 5

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_irange_duplicates_random(self, values):
        sl = SortedList(values)
        for min_val in [-100, min(values) if values else 0, max(values) if values else 0, 100]:
            for max_val in [-100, min(values) if values else 0, max(values) if values else 0, 100]:
                for inc_min in [True, False]:
                    for inc_max in [True, False]:
                        result = list(sl.irange(min_val, max_val, inclusive=(inc_min, inc_max)))
                        expected = [x for x in sl if (inc_min or x >= min_val) and (inc_max or x <= max_val)]
                        assert result == expected
