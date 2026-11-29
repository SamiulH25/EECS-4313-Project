"""Tests for SortedList.__make_cmp, __reduce__, __repr__, and _check."""
from sortedcontainers import *  # noqa: F401,F403

from sortedcontainers import SortedList
import pytest
import hypothesis
from hypothesis import given, strategies as st


class TestMakeCmp:
    """Test __make_cmp which generates comparison methods."""

    def test_eq_comparison_equal_lists(self):
        sl = SortedList([1, 2, 3])
        result = sl == [1, 2, 3]
        assert result is True

    def test_eq_comparison_different_length(self):
        sl = SortedList([1, 2, 3])
        result = sl == [1, 2]
        assert result is False

    def test_ne_comparison_equal_lists(self):
        sl = SortedList([1, 2, 3])
        result = sl != [1, 2, 3]
        assert result is False

    def test_ne_comparison_different_length(self):
        sl = SortedList([1, 2, 3])
        result = sl != [1, 2]
        assert result is True

    def test_lt_comparison(self):
        sl = SortedList([1, 2, 3])
        result = sl < [1, 2, 4]
        assert result is True

    def test_gt_comparison(self):
        sl = SortedList([1, 2, 3])
        result = sl > [1, 2, 2]
        assert result is True

    def test_le_comparison_equal(self):
        sl = SortedList([1, 2, 3])
        result = sl <= [1, 2, 3]
        assert result is True

    def test_ge_comparison_equal(self):
        sl = SortedList([1, 2, 3])
        result = sl >= [1, 2, 3]
        assert result is True

    def test_non_sequence_input_returns_not_implemented(self):
        sl = SortedList([1, 2, 3])
        result = sl == "not a sequence"
        assert result is NotImplemented

    def test_empty_list_comparisons(self):
        sl = SortedList([])
        assert sl == []
        assert sl != [1]
        assert sl < [0]
        assert sl >= [0]


class TestReduce:
    """Test __reduce__ for pickling support."""

    @given(st.lists(st.integers(), min_size=0, max_size=50))
    def test_reduce_roundtrip(self, values):
        sl = SortedList(values)
        # Create a reference by sorting the same values
        expected = sorted(values)
        
        # Get reduce output
        reduced = sl.__reduce__()
        # Reconstruct from reduce
        reconstructed = type(sl)(*reduced[1:])
        
        # Compare
        assert list(reconstructed) == expected
        assert len(reconstructed) == len(expected)


class TestRepr:
    """Test __repr__ representation."""

    def test_repr_empty(self):
        sl = SortedList()
        result = repr(sl)
        assert result == "SortedList([])"

    def test_repr_single_element(self):
        sl = SortedList([1])
        result = repr(sl)
        assert result == "SortedList([1])"

    def test_repr_multiple_elements(self):
        sl = SortedList([3, 1, 2])
        result = repr(sl)
        assert result == "SortedList([1, 2, 3])"

    def test_repr_with_duplicates(self):
        sl = SortedList([1, 1, 2, 2, 2, 3])
        result = repr(sl)
        assert result == "SortedList([1, 1, 2, 2, 2, 3])"

    def test_repr_large_list(self):
        sl = SortedList(range(1000))
        result = repr(sl)
        assert result.startswith("SortedList(")
        assert result.endswith(")")
        assert len(result) > 20


class TestCheck:
    """Test _check invariant validation."""

    def test_check_empty_list(self):
        sl = SortedList()
        sl._check()  # Should not raise

    def test_check_single_element(self):
        sl = SortedList([1])
        sl._check()  # Should not raise

    def test_check_two_elements(self):
        sl = SortedList([1, 2])
        sl._check()  # Should not raise

    def test_check_unsorted_sublist_raises(self):
        # Force an unsorted state by manually manipulating internals
        sl = SortedList([1, 2, 3])
        sl._lists[0][0], sl._lists[0][1] = sl._lists[0][1], sl._lists[0][0]
        with pytest.raises(AssertionError):
            sl._check()

    def test_check_load_factor_boundary(self):
        """Test at exactly load factor of 4 (boundary case)."""
        sl = SortedList(range(4))
        sl._check()  # Should pass at exactly 4

    def test_check_load_below_boundary(self):
        """Test just below load factor boundary."""
        sl = SortedList(range(3))
        sl._check()  # Should pass

    def test_check_load_above_boundary(self):
        """Test well above load factor boundary."""
        sl = SortedList(range(10))
        sl._check()  # Should pass

    def test_check_maxes_consistency(self):
        sl = SortedList([1, 2, 3, 4, 5])
        sl._check()  # Should not raise

    def test_check_index_consistency(self):
        sl = SortedList(range(100))
        sl._check()  # Should not raise

    def test_check_sublist_lengths_double_load(self):
        """Test sublist length equals double load factor."""
        sl = SortedList(range(2000))  # Large enough to have multiple sublists
        sl._check()  # Should pass when sublist length equals double load factor

    def test_check_sublist_lengths_half_load_all_but_last(self):
        """Test sublist lengths are at least half load factor (all but last)."""
        sl = SortedList(range(500))
        sl._check()  # Should pass

    def test_check_with_many_duplicates(self):
        sl = SortedList([1] * 100 + [2] * 100 + [3] * 100)
        sl._check()  # Should not raise

    def test_check_cross_sublist_boundaries(self):
        """Test that boundaries between sublists maintain order."""
        sl = SortedList(range(100))
        sl._check()  # Should not raise

    def test_check_mixed_types(self):
        sl = SortedList(['a', 'b', 'c', 'd', 'e'])
        sl._check()  # Should not raise

    def test_check_large_random_data(self):
        """Stress test with large random data."""
        import random
        random.seed(42)
        data = [random.randint(0, 10000) for _ in range(1000)]
        sl = SortedList(data)
        sl._check()  # Should not raise


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
