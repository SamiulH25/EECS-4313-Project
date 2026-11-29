from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st


class TestCheckIndexAndMaxes:
    """Test the index and maxes consistency checks in _check()."""

    def test_check_index_with_one_sublist(self):
        sl = SortedList([1, 2, 3])
        # After building, _index should be consistent
        sl._check()
        assert sl._index[0] == 3  # Leaf node equals length of sublist
        assert len(sl._index) == sl._offset + 1

    def test_check_maxes_with_multiple_sublists(self):
        sl = SortedList(range(100))
        sl._check()
        for i, (max_val, sublist) in enumerate(zip(sl._maxes, sl._lists)):
            assert max_val == sublist[-1], f"maxes[{i}] mismatch: {max_val} != {sublist[-1]}"

    def test_check_index_branch_nodes(self):
        sl = SortedList(range(500))
        sl._check()
        # Branch nodes should sum their children
        for pos in range(sl._offset):
            child = (pos << 2) + 1
            if child < len(sl._index):
                if child + 1 < len(sl._index):
                    assert sl._index[child] + sl._index[child + 1] == sl._index[pos]
                elif child == len(sl._index) - 1:
                    assert sl._index[child] == sl._index[pos]
                else:
                    assert sl._index[pos] == 0


class TestMakeCmpComparison:
    """Test __make_cmp comparator methods."""

    def test_eq_comparison_equal_lists(self):
        sl = SortedList([1, 2, 3])
        other = [1, 2, 3]
        assert sl == other
        assert not (sl != other)

    def test_ne_comparison_different_lists(self):
        sl = SortedList([1, 2, 3])
        other = [1, 2, 4]
        assert sl != other
        assert not (sl == other)

    def test_gt_comparison(self):
        sl = SortedList([3, 4, 5])
        other = [1, 2, 3]
        assert sl > other
        assert not (sl <= other)

    def test_lt_comparison(self):
        sl = SortedList([1, 2, 3])
        other = [3, 4, 5]
        assert sl < other
        assert not (sl >= other)

    def test_ge_comparison_equal(self):
        sl = SortedList([1, 2, 3])
        other = [1, 2, 3]
        assert sl >= other
        assert not (sl < other)

    def test_le_comparison_equal(self):
        sl = SortedList([1, 2, 3])
        other = [1, 2, 3]
        assert sl <= other
        assert not (sl > other)

    def test_non_sequence_returns_not_implemented(self):
        sl = SortedList([1, 2, 3])
        with pytest.raises(TypeError):
            sl == "not a sequence"
        with pytest.raises(TypeError):
            sl != "not a sequence"
        with pytest.raises(TypeError):
            sl > 123
        with pytest.raises(TypeError):
            sl < 123
        with pytest.raises(TypeError):
            sl >= 123
        with pytest.raises(TypeError):
            sl <= 123


class TestReduceRoundtrip:
    """Test __reduce__ method for pickling."""

    def test_reduce_simple_list(self):
        sl = SortedList([3, 1, 2])
        reduced = sl.__reduce__()
        # Should reconstruct the same list
        cls, args = reduced
        reconstructed = cls(*args)
        assert list(reconstructed) == list(sl)

    def test_reduce_empty_list(self):
        sl = SortedList()
        reduced = sl.__reduce__()
        cls, args = reduced
        reconstructed = cls(*args)
        assert list(reconstructed) == []

    def test_reduce_large_list(self):
        sl = SortedList(range(1000))
        reduced = sl.__reduce__()
        cls, args = reduced
        reconstructed = cls(*args)
        assert list(reconstructed) == list(sl)


class TestReprVariations:
    """Test __repr__ method with various inputs."""

    def test_repr_empty(self):
        sl = SortedList()
        assert repr(sl) == "SortedList([])"

    def test_repr_single_element(self):
        sl = SortedList([5])
        assert repr(sl) == "SortedList([5])"

    def test_repr_duplicates(self):
        sl = SortedList([1, 1, 1, 1])
        assert repr(sl) == "SortedList([1, 1, 1, 1])"

    def test_repr_mixed_types_comparable(self):
        sl = SortedList([1, 'a', 2])
        assert repr(sl) == "SortedList([1, 'a', 2])"


class TestCheckInvariants:
    """Test various invariant checks in _check()."""

    def test_check_load_factor_boundary_low(self):
        """Test check when load factor is at minimum (>= 4)."""
        sl = SortedList()
        sl._reset(4)
        sl.add(1)
        sl._check()  # Should not raise

    def test_check_load_factor_boundary_high(self):
        """Test check with high load factor."""
        sl = SortedList()
        sl._reset(10000)
        sl.add(1)
        sl._check()  # Should not raise

    def test_check_sublist_lengths_double_load(self):
        """Test that sublists don't exceed double load factor."""
        sl = SortedList()
        sl._reset(100)
        # Add enough elements to potentially trigger expansion
        sl.update(range(200))
        sl._check()
        double = sl._load << 1
        for sublist in sl._lists:
            assert len(sublist) <= double

    def test_check_sublist_lengths_half_load_all_but_last(self):
        """Test that all but last sublist have length >= half load."""
        sl = SortedList()
        sl._reset(100)
        sl.update(range(150))
        sl._check()
        half = sl._load >> 1
        for pos in range(len(sl._lists) - 1):
            assert len(sl._lists[pos]) >= half

    def test_check_cross_sublist_boundaries(self):
        """Test that boundaries between sublists are sorted."""
        sl = SortedList(range(100))
        sl._check()
        for pos in range(1, len(sl._lists)):
            assert sl._lists[pos - 1][-1] <= sl._lists[pos][0]

    def test_check_unsorted_sublist_raises(self):
        """Test that unsorted sublist detection works."""
        sl = SortedList()
        sl._reset(100)
        # Manually create an unsorted state
        sl._lists = [[3, 1, 2]]
        sl._len = 3
        with pytest.raises(AssertionError):
            sl._check()


class TestCheckWithHypothesis:
    """Stress tests using hypothesis."""

    @given(st.lists(st.integers(), min_size=0, max_size=50))
    def test_check_random_data(self, data):
        sl = SortedList(data)
        sl._check()

    @given(st.lists(st.text(), min_size=0, max_size=50))
    def test_check_strings_random_data(self, data):
        sl = SortedList(data)
        sl._check()

    @given(st.integers(min_value=1, max_value=100))
    def test_check_various_load_factors(self, load_factor):
        sl = SortedList()
        sl._reset(load_factor)
        sl.update(range(50))
        sl._check()

    @given(st.lists(st.integers(), min_size=0, max_size=100))
    def test_make_cmp_random_sequences(self, data):
        sl = SortedList(data)
        other = data.copy()
        random.shuffle(other)
        for op_name, expected_result in [
            ('__eq__', data == other),
            ('__ne__', data != other),
        ]:
            attr = getattr(sl, op_name)
            result = attr(other)
            assert result == expected_result, f"{op_name} failed for {data}"
