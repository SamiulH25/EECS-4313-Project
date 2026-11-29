"""Tests for SortedKeyList.bisect_key_right, count, copy, index."""
from sortedcontainers import *  # noqa: F401,F403

from operator import neg
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList


class TestBisectKeyRight:
    def test_empty_list(self):
        skl = SortedKeyList(key=neg)
        assert skl.bisect_key_right(-5) == 0

    def test_single_element(self):
        skl = SortedKeyList([1], key=neg)
        assert skl.bisect_key_right(1) == 1
        assert skl.bisect_key_right(2) == 1
        assert skl.bisect_key_right(0) == 0

    def test_with_duplicates(self):
        skl = SortedKeyList([1, 1, 1], key=neg)
        # bisect_key_right should return index after all existing keys
        assert skl.bisect_key_right(1) == 3
        assert skl.bisect_key_right(2) == 3
        assert skl.bisect_key_right(0) == 0

    def test_boundary_exact_match(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        # key=-1 exists in list, bisect_right should place it after
        assert skl.bisect_key_right(-1) == 2

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_random_values(self, values):
        skl = SortedKeyList(values, key=neg)
        ref = sorted(values, key=neg)
        for val in set(values):
            expected = sum(1 for x in ref if -x > -val)
            actual = skl.bisect_key_right(val)
            assert actual == expected, f"bisect_key_right({val}) failed"


class TestCount:
    def test_empty_list(self):
        skl = SortedKeyList(key=neg)
        assert skl.count(1) == 0

    def test_count_zero_occurrences(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.count(4) == 0

    def test_count_one_occurrence(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.count(2) == 1

    def test_count_multiple_occurrences(self):
        skl = SortedKeyList([1, 1, 1, 2, 2], key=neg)
        assert skl.count(1) == 3
        assert skl.count(2) == 2

    def test_count_all_same(self):
        skl = SortedKeyList([5, 5, 5, 5], key=neg)
        assert skl.count(5) == 4

    def test_count_with_duplicates_and_key(self):
        skl = SortedKeyList([1, 1, 1], key=neg)
        assert skl.count(1) == 3

    def test_count_boundary_below_min(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.count(0) == 0

    def test_count_boundary_above_max(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.count(4) == 0

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_random_counts(self, values):
        skl = SortedKeyList(values, key=neg)
        from collections import Counter
        counter = Counter(values)
        for val in set(values):
            assert skl.count(val) == counter[val]


class TestCopy:
    def test_copy_empty(self):
        skl = SortedKeyList(key=neg)
        copy = skl.copy()
        assert len(copy) == 0

    def test_copy_single(self):
        skl = SortedKeyList([1], key=neg)
        copy = skl.copy()
        assert list(copy) == [1]

    def test_copy_with_duplicates(self):
        skl = SortedKeyList([1, 1, 1], key=neg)
        copy = skl.copy()
        assert list(copy) == [1, 1, 1]

    def test_copy_independent_modification(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        copy = skl.copy()
        skl.add(4)
        assert 4 not in copy
        assert len(copy) == 3

    def test_copy_preserves_key(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        copy = skl.copy()
        assert copy.key == skl.key

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_copy_random(self, values):
        skl = SortedKeyList(values, key=neg)
        copy = skl.copy()
        assert list(copy) == list(skl)


class TestIndex:
    def test_index_not_found(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        with pytest.raises(ValueError):
            skl.index(4)

    def test_index_first(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.index(1) == 0

    def test_index_middle(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.index(2) == 1

    def test_index_last(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.index(3) == 2

    def test_index_with_duplicates(self):
        skl = SortedKeyList([1, 1, 1], key=neg)
        assert skl.index(1) == 0

    def test_index_start_default(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.index(2) == 1

    def test_index_stop_default(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.index(2) == 1

    def test_index_out_of_bounds_start(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        with pytest.raises(ValueError):
            skl.index(2, start=5)

    def test_index_out_of_bounds_stop(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        with pytest.raises(ValueError):
            skl.index(2, stop=-5)

    def test_index_negative_start(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        # index(2) is at position 1, which is len-2 = 3-2 = 1
        assert skl.index(2, start=-2) == 1

    def test_index_negative_stop(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        # index(2) is at position 1, which is >= len-2 = 1
        assert skl.index(2, stop=-1) == 1

    def test_index_equal_start_stop(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        with pytest.raises(ValueError):
            skl.index(2, start=1, stop=1)

    def test_index_value_at_boundary(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        assert skl.index(1, start=0, stop=3) == 0
        assert skl.index(3, start=0, stop=3) == 2
        with pytest.raises(ValueError):
            skl.index(1, start=1, stop=3)
        with pytest.raises(ValueError):
            skl.index(3, start=0, stop=2)

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_index_random(self, values):
        skl = SortedKeyList(values, key=neg)
        for val in set(values):
            idx = skl.index(val)
            assert skl[idx] == val
            assert 0 <= idx < len(skl)


class TestCrossMethodConsistency:
    def test_bisect_vs_contains(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        for val in [-10, -1, -2, -3, -4]:
            pos = skl.bisect_key_right(val)
            if pos > 0 and pos <= len(skl):
                assert val in skl or not (skl[pos-1] == val if pos > 0 else True)

    def test_count_vs_contains(self):
        skl = SortedKeyList([1, 1, 1, 2, 2], key=neg)
        for val in [1, 2, 3]:
            count = skl.count(val)
            if count > 0:
                assert val in skl
            else:
                assert val not in skl

    def test_index_vs_contains(self):
        skl = SortedKeyList([1, 2, 3], key=neg)
        for val in [1, 2, 3, 4]:
            if val in skl:
                assert skl.index(val) != -1
            else:
                with pytest.raises(ValueError):
                    skl.index(val)
