from sortedcontainers import *  # noqa: F401,F403
from sortedcontainers import SortedKeyList
import pytest
from hypothesis import given, strategies as st


def reference_bisect_key_right(values, key_func, insert_key):
    """Reference implementation of bisect_key_right."""
    if not values:
        return 0
    sorted_vals = sorted(values, key=key_func)
    idx = 0
    for i, v in enumerate(sorted_vals):
        if key_func(v) >= insert_key:
            idx = i + 1
    return idx


def reference_count(values, key_func, target_value):
    """Reference implementation of count."""
    return sum(1 for v in values if key_func(v) == key_func(target_value) and v == target_value)


def reference_index(values, key_func, target_value, start=None, stop=None):
    """Reference implementation of index."""
    if start is None:
        start = 0
    if stop is None:
        stop = len(values)
    
    if start < 0:
        start += len(values)
    if start < 0:
        start = 0
    
    if stop < 0:
        stop += len(values)
    if stop > len(values):
        stop = len(values)
    
    if start >= stop:
        raise ValueError(f'{target_value!r} is not in list')
    
    sorted_vals = sorted(values, key=key_func)
    try:
        idx = sorted_vals.index(target_value)
        loc = values.index(sorted_vals[idx])
        if start <= loc < stop:
            return loc
    except ValueError:
        pass
    
    # Check all occurrences
    for i, v in enumerate(values):
        if i < start or i >= stop:
            continue
        if v == target_value:
            return i
    
    raise ValueError(f'{target_value!r} is not in list')


class TestBisectKeyRight:
    def test_empty_list(self):
        skl = SortedKeyList(key=lambda x: x)
        assert skl.bisect_key_right(5) == 0

    def test_insertion_after_existing(self):
        skl = SortedKeyList([1, 3, 5], key=lambda x: x)
        assert skl.bisect_key_right(3) == 2  # Should be after the existing 3

    @given(st.integers(min_value=-100, max_value=100))
    def test_random_values(self, val):
        for base_val in range(-10, 11):
            skl = SortedKeyList(range(base_val, base_val + 5), key=lambda x: x)
            expected = reference_bisect_key_right(list(skl), lambda x: x, val)
            actual = skl.bisect_key_right(val)
            assert actual == expected, f"For value {val}, expected {expected}, got {actual}"


class TestCount:
    def test_empty_list(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        assert skl.count(5) == 0

    def test_single_occurrence(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        assert skl.count(2) == 1

    def test_multiple_occurrences(self):
        skl = SortedKeyList([1, 1, 2, 2, 2, 3], key=lambda x: x)
        assert skl.count(2) == 3

    def test_with_duplicates_and_key(self):
        from operator import neg
        skl = SortedKeyList([4, 4, 4, 4, 3, 3, 3, 2, 2, 1], key=neg)
        assert skl.count(2) == 2

    def test_all_same(self):
        skl = SortedKeyList([7, 7, 7, 7], key=lambda x: x)
        assert skl.count(7) == 4

    @given(st.lists(st.integers(min_value=0, max_value=10), min_size=0, max_size=20))
    def test_random_lists(self, lst):
        skl = SortedKeyList(lst, key=lambda x: x)
        target = lst[0] if lst else 99
        expected = sum(1 for x in lst if x == target)
        assert skl.count(target) == expected

    def test_boundary_below_min(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        assert skl.count(0) == 0

    def test_boundary_above_max(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        assert skl.count(10) == 0


class TestIndex:
    def test_empty_list_raises(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        with pytest.raises(ValueError):
            skl.index(5)

    def test_first_occurrence(self):
        skl = SortedKeyList([1, 2, 2, 3], key=lambda x: x)
        assert skl.index(2) == 1

    def test_middle_occurrence(self):
        skl = SortedKeyList([1, 2, 2, 3], key=lambda x: x)
        assert skl.index(2, start=0, stop=4) == 1

    def test_last_occurrence_in_range(self):
        skl = SortedKeyList([1, 2, 2, 3], key=lambda x: x)
        assert skl.index(2, start=1, stop=4) == 1

    def test_not_found_raises(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        with pytest.raises(ValueError):
            skl.index(5)

    def test_equal_start_stop_raises(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        with pytest.raises(ValueError):
            skl.index(2, start=1, stop=1)

    def test_negative_start_boundaries(self):
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        assert skl.index(3, start=-3) == 2

    def test_negative_stop_boundaries(self):
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        assert skl.index(3, stop=-2) == 2

    def test_out_of_bounds_start_raises(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        with pytest.raises(ValueError):
            skl.index(2, start=5, stop=10)

    def test_out_of_bounds_stop_raises(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        with pytest.raises(ValueError):
            skl.index(2, start=0, stop=-5)

    def test_index_with_duplicates(self):
        skl = SortedKeyList([1, 2, 2, 3], key=lambda x: x)
        assert skl.index(2) == 1

    def test_index_value_at_boundary(self):
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        assert skl.index(1, start=0, stop=5) == 0
        assert skl.index(5, start=0, stop=5) == 4

    def test_index_start_default(self):
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        assert skl.index(3) == 2

    def test_index_stop_default(self):
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        assert skl.index(3) == 2

    def test_index_not_found(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        with pytest.raises(ValueError):
            skl.index(5)


class TestCopy:
    def test_copy_independent_modification(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        copy = skl.copy()
        copy.add(4)
        assert 4 not in skl

    def test_copy_preserves_key(self):
        from operator import neg
        skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
        copy = skl.copy()
        assert copy.key == skl.key
        assert copy == list(reversed(skl))

    def test_copy_empty(self):
        skl = SortedKeyList([])
        copy = skl.copy()
        assert copy == []
        assert len(copy) == 0

    def test_copy_single(self):
        skl = SortedKeyList([42], key=lambda x: x)
        copy = skl.copy()
        assert copy == [42]

    def test_copy_with_duplicates(self):
        skl = SortedKeyList([1, 1, 2, 2, 3], key=lambda x: x)
        copy = skl.copy()
        assert copy == [1, 1, 2, 2, 3]

    def test_copy_random(self):
        import random
        random.seed(42)
        data = [random.randint(0, 100) for _ in range(50)]
        skl = SortedKeyList(data, key=lambda x: x)
        copy = skl.copy()
        assert copy == list(skl)
        assert len(copy) == len(skl)


class TestCrossMethodConsistency:
    def test_bisect_vs_contains(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        for val in range(-1, 6):
            in_list = val in skl
            bisect = skl.bisect_key_right(val)
            assert (in_list and bisect > 0) or (not in_list and bisect <= len(skl)), \
                f"Value {val}: in_list={in_list}, bisect={bisect}"

    def test_count_vs_contains(self):
        skl = SortedKeyList([1, 2, 2, 3], key=lambda x: x)
        for val in range(0, 5):
            count = skl.count(val)
            in_list = val in skl
            assert (count > 0) == in_list, f"Value {val}: count={count}, in_list={in_list}"

    def test_index_vs_contains(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        for val in range(-1, 5):
            if val in skl:
                try:
                    idx = skl.index(val)
                    assert val in skl, f"index({val}) succeeded but {val} not in list"
                except ValueError:
                    assert val not in skl, f"index({val}) raised but {val} in list"
            else:
                with pytest.raises(ValueError):
                    skl.index(val)

    def test_boundary_exact_match(self):
        skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x)
        for val in [1, 5]:
            assert val in skl
            assert skl.count(val) > 0
            try:
                idx = skl.index(val)
                assert idx >= 0
            except ValueError:
                assert False, f"index({val}) should succeed"


class TestDifferentialModelBased:
    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=30))
    def test_bisect_model_consistency(self, lst):
        skl = SortedKeyList(lst, key=lambda x: x)
        for val in [-1, 0, 50, 100, 200]:
            expected = reference_bisect_key_right(list(skl), lambda x: x, val)
            actual = skl.bisect_key_right(val)
            assert actual == expected, f"For value {val}, expected {expected}, got {actual}"

    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=30))
    def test_count_model_consistency(self, lst):
        skl = SortedKeyList(lst, key=lambda x: x)
        if lst:
            target = lst[0]
            expected = reference_count(lst, lambda x: x, target)
            actual = skl.count(target)
            assert actual == expected, f"For value {target}, expected {expected}, got {actual}"

    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=30))
    def test_index_model_consistency(self, lst):
        skl = SortedKeyList(lst, key=lambda x: x)
        if lst:
            target = lst[0]
            expected = reference_index(lst, lambda x: x, target)
            actual = skl.index(target)
            assert actual == expected, f"For value {target}, expected {expected}, got {actual}"


class TestInternalThresholds:
    def test_large_list_bisect(self):
        skl = SortedKeyList(range(10000), key=lambda x: x)
        for val in [0, 5000, 9999]:
            result = skl.bisect_key_right(val)
            expected = val + 1
            assert result == expected, f"Large list bisect failed for {val}"

    def test_large_list_count(self):
        skl = SortedKeyList([1, 2, 3] * 3334, key=lambda x: x)
        for val in [1, 2, 3]:
            count = skl.count(val)
            assert count == 3334, f"Large list count failed for {val}"

    def test_large_list_index(self):
        skl = SortedKeyList(range(10000), key=lambda x: x)
        for val in [0, 5000, 9999]:
            idx = skl.index(val)
            assert idx == val, f"Large list index failed for {val}"


class TestEdgeCases:
    def test_single_element(self):
        skl = SortedKeyList([42], key=lambda x: x)
        assert skl.bisect_key_right(42) == 1
        assert skl.count(42) == 1
        assert skl.index(42) == 0

    def test_two_elements(self):
        skl = SortedKeyList([1, 2], key=lambda x: x)
        assert skl.bisect_key_right(1) == 1
        assert skl.bisect_key_right(2) == 2
        assert skl.count(1) == 1
        assert skl.count(2) == 1
        assert skl.index(1) == 0
        assert skl.index(2) == 1

    def test_three_elements(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        assert skl.bisect_key_right(1) == 1
        assert skl.bisect_key_right(2) == 2
        assert skl.bisect_key_right(3) == 3
        assert skl.count(1) == 1
        assert skl.count(2) == 1
        assert skl.count(3) == 1
        assert skl.index(1) == 0
        assert skl.index(2) == 1
        assert skl.index(3) == 2

    def test_repeated_operations(self):
        skl = SortedKeyList([1, 2, 3], key=lambda x: x)
        for _ in range(100):
            assert skl.bisect_key_right(2) == 2
            assert skl.count(2) == 1
            assert skl.index(2) == 1
