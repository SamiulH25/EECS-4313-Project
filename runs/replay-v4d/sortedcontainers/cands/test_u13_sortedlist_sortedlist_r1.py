"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


class TestBisectLeft:
    """Test bisect_left implementation."""

    def test_empty_list(self):
        sl = SortedList()
        assert sl.bisect_left(5) == 0

    def test_single_element_less(self):
        sl = SortedList([10])
        assert sl.bisect_left(5) == 0
        assert sl.bisect_left(10) == 0
        assert sl.bisect_left(15) == 1

    def test_single_element_equal(self):
        sl = SortedList([10])
        assert sl.bisect_left(10) == 0

    def test_multiple_elements_boundary(self):
        sl = SortedList([10, 20, 30])
        assert sl.bisect_left(10) == 0
        assert sl.bisect_left(15) == 1
        assert sl.bisect_left(20) == 1
        assert sl.bisect_left(25) == 2
        assert sl.bisect_left(30) == 2
        assert sl.bisect_left(35) == 3

    def test_duplicates(self):
        sl = SortedList([10, 10, 10, 20, 20])
        assert sl.bisect_left(10) == 0
        assert sl.bisect_left(20) == 3

    def test_all_same_value(self):
        sl = SortedList([5, 5, 5, 5])
        assert sl.bisect_left(5) == 0
        assert sl.bisect_left(4) == 0
        assert sl.bisect_left(6) == 4

    @given(st.integers(-100, 100), st.lists(st.integers(), min_size=0, max_size=10))
    def test_random_values(self, value, lst):
        sl = SortedList(lst)
        # Compare against standard library bisect
        import bisect
        expected = bisect.bisect_left(list(sl), value)
        actual = sl.bisect_left(value)
        assert actual == expected


class TestBisectRight:
    """Test bisect_right implementation."""

    def test_empty_list(self):
        sl = SortedList()
        assert sl.bisect_right(5) == 0

    def test_single_element_less(self):
        sl = SortedList([10])
        assert sl.bisect_right(5) == 0
        assert sl.bisect_right(10) == 1
        assert sl.bisect_right(15) == 1

    def test_single_element_equal(self):
        sl = SortedList([10])
        assert sl.bisect_right(10) == 1

    def test_multiple_elements_boundary(self):
        sl = SortedList([10, 20, 30])
        assert sl.bisect_right(10) == 1
        assert sl.bisect_right(15) == 2
        assert sl.bisect_right(20) == 2
        assert sl.bisect_right(25) == 3
        assert sl.bisect_right(30) == 3
        assert sl.bisect_right(35) == 4

    def test_duplicates(self):
        sl = SortedList([10, 10, 10, 20, 20])
        assert sl.bisect_right(10) == 3
        assert sl.bisect_right(20) == 5

    def test_all_same_value(self):
        sl = SortedList([5, 5, 5, 5])
        assert sl.bisect_right(5) == 4
        assert sl.bisect_right(4) == 0
        assert sl.bisect_right(6) == 4

    @given(st.integers(-100, 100), st.lists(st.integers(), min_size=0, max_size=10))
    def test_random_values(self, value, lst):
        sl = SortedList(lst)
        import bisect
        expected = bisect.bisect_right(list(sl), value)
        actual = sl.bisect_right(value)
        assert actual == expected


class TestLen:
    """Test __len__ implementation."""

    def test_empty(self):
        sl = SortedList()
        assert len(sl) == 0

    def test_single(self):
        sl = SortedList([10])
        assert len(sl) == 1

    def test_many(self):
        sl = SortedList(range(10000))
        assert len(sl) == 10000

    def test_additions(self):
        sl = SortedList()
        assert len(sl) == 0
        sl.add(10)
        assert len(sl) == 1
        sl.add(5)
        assert len(sl) == 2
        sl.add(5)
        assert len(sl) == 3

    def test_deletions(self):
        sl = SortedList([10, 20, 30, 40, 50])
        assert len(sl) == 5
        del sl[2]
        assert len(sl) == 4
        sl.pop()
        assert len(sl) == 3

    def test_clear(self):
        sl = SortedList(range(100))
        assert len(sl) == 100
        sl.clear()
        assert len(sl) == 0


class TestIrange:
    """Test irange implementation."""

    def test_empty_list(self):
        sl = SortedList()
        assert list(sl.irange()) == []

    def test_full_range_default(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange())
        assert result == ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']

    def test_min_only_inclusive(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange('c'))
        assert result == ['c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']

    def test_max_only_inclusive(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange(maximum='f'))
        assert result == ['a', 'b', 'c', 'd', 'e', 'f']

    def test_both_bounds_inclusive(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange('c', 'f'))
        assert result == ['c', 'd', 'e', 'f']

    def test_both_bounds_exclusive(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange('c', 'f', inclusive=(False, False)))
        assert result == ['d', 'e']

    def test_min_exclusive_max_inclusive(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange('c', 'f', inclusive=(False, True)))
        assert result == ['d', 'e', 'f']

    def test_min_inclusive_max_exclusive(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange('c', 'f', inclusive=(True, False)))
        assert result == ['c', 'd', 'e']

    def test_reverse_order(self):
        sl = SortedList('abcdefghij')
        result = list(sl.irange('c', 'f', reverse=True))
        assert result == ['f', 'e', 'd', 'c']

    def test_no_matches(self):
        sl = SortedList('abc')
        result = list(sl.irange('d', 'z'))
        assert result == []

    def test_exact_boundary_at_end(self):
        sl = SortedList([1, 2, 3, 4, 5])
        result = list(sl.irange(minimum=5, maximum=5, inclusive=(True, True)))
        assert result == [5]

    def test_exact_boundary_at_start(self):
        sl = SortedList([1, 2, 3, 4, 5])
        result = list(sl.irange(minimum=1, maximum=1, inclusive=(True, True)))
        assert result == [1]

    def test_with_duplicates(self):
        sl = SortedList([1, 1, 1, 2, 2, 3])
        result = list(sl.irange(minimum=1, maximum=2, inclusive=(True, True)))
        assert result == [1, 1, 1, 2, 2]

    def test_large_list(self):
        sl = SortedList(range(10000))
        result = list(sl.irange(minimum=5000, maximum=5005, inclusive=(True, True)))
        assert result == [5000, 5001, 5002, 5003, 5004, 5005]


class TestConsistency:
    """Cross-method consistency tests at boundaries."""

    def test_bisect_left_vs_index(self):
        sl = SortedList([10, 20, 30])
        for val in [10, 15, 20, 25, 30]:
            idx = sl.bisect_left(val)
            if idx < len(sl):
                assert sl[idx] >= val or (val not in sl and idx == len(sl))

    def test_bisect_right_vs_index(self):
        sl = SortedList([10, 20, 30])
        for val in [10, 15, 20, 25, 30]:
            idx = sl.bisect_right(val)
            if idx < len(sl):
                assert sl[idx] > val or (val not in sl and idx == len(sl))

    def test_irange_boundaries_match(self):
        sl = SortedList([1, 2, 3, 4, 5])
        for min_val in range(0, 7):
            for max_val in range(0, 7):
                for inc_min in [True, False]:
                    for inc_max in [True, False]:
                        result = list(sl.irange(min_val, max_val, inclusive=(inc_min, inc_max)))
                        expected = []
                        for v in sl:
                            include = True
                            if not inc_min:
                                include = v > min_val
                            if not inc_max:
                                include = include and v < max_val
                            if include:
                                expected.append(v)
                        assert result == expected

    def test_len_after_operations(self):
        sl = SortedList([1, 2, 3, 4, 5])
        assert len(sl) == 5
        sl.add(6)
        assert len(sl) == 6
        sl.remove(3)
        assert len(sl) == 5
        sl.clear()
        assert len(sl) == 0
