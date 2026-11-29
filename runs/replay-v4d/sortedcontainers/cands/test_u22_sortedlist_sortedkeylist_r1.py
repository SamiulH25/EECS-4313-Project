from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import random

from hypothesis import given, strategies as st

import pytest

try:
    from sortedcontainers import SortedKeyList
except ImportError:
    raise ImportError("sortedcontainers not found. Install it with `pip install sortedcontainers`")


def modulo(val):
    return val % 10


class TestSortedKeyListAddMulReduceReprCheck:
    """Tests for SortedKeyList.__add__, __mul__, __reduce__, __repr__, and _check."""

    def test_add_simple(self):
        """__add__ should concatenate two sorted-key lists correctly."""
        skl1 = SortedKeyList([5, 4, 3], key=lambda x: -x)
        skl2 = SortedKeyList([2, 1, 0], key=lambda x: -x)
        result = skl1 + skl2
        expected = [5, 4, 3, 2, 1, 0]
        assert list(result) == expected

    def test_add_with_unsorted_other(self):
        """__add__ should sort the other iterable when added."""
        skl = SortedKeyList([3, 1, 2], key=lambda x: -x)
        result = skl + [4, 0, 5]
        expected = [5, 4, 3, 2, 1, 0]
        assert list(result) == expected

    def test_mul_basic(self):
        """__mul__ should repeat values num times in sorted order."""
        skl = SortedKeyList([3, 2, 1], key=lambda x: -x)
        result = skl * 2
        expected = [3, 3, 2, 2, 1, 1]
        assert list(result) == expected

    def test_mul_by_zero(self):
        """__mul__ by zero should return empty list."""
        skl = SortedKeyList([1, 2, 3], key=lambda x: -x)
        result = skl * 0
        assert list(result) == []

    def test_reduce_roundtrip(self):
        """__reduce__ should allow reconstruction of the object."""
        skl = SortedKeyList([5, 4, 3, 2, 1], key=lambda x: -x)
        func, args = skl.__reduce__()
        reconstructed = func(*args)
        assert list(reconstructed) == list(skl)
        assert reconstructed.key == skl.key

    def test_repr_contains_key(self):
        """__repr__ should include the key function."""
        skl = SortedKeyList([1, 2, 3], key=lambda x: x * 2)
        repr_str = repr(skl)
        assert 'key=' in repr_str

    def test_check_load_factor_minimum(self):
        """_check should verify load factor is at least 4."""
        # Create a small list that might trigger the boundary
        skl = SortedKeyList(range(10), key=lambda x: x)
        skl._load = 4  # Set to minimum allowed
        try:
            skl._check()
        except AssertionError:
            pytest.fail("_check raised AssertionError for load=4 which should be valid")

    def test_check_load_factor_below_minimum(self):
        """_check should fail if load factor is below 4."""
        skl = SortedKeyList(range(10), key=lambda x: x)
        skl._load = 3  # Below minimum
        with pytest.raises(AssertionError):
            skl._check()

    def test_check_sublist_lengths_boundaries(self):
        """_check should verify sublist lengths are within bounds (half to double load)."""
        # Force a specific load factor
        skl = SortedKeyList(range(100), key=lambda x: x)
        skl._reset(10)  # Load factor of 10, half=5, double=20
        
        # Check that all sublists respect the bounds
        try:
            skl._check()
        except AssertionError:
            pytest.fail("_check raised AssertionError unexpectedly")

    def test_check_keys_match_values(self):
        """_check should verify _keys matches key applied to _lists."""
        skl = SortedKeyList([10, 20, 30], key=lambda x: x // 10)
        try:
            skl._check()
        except AssertionError:
            pytest.fail("_check failed on keys/values match")

    def test_check_inter_sublist_order(self):
        """_check should verify beginning/end of sublists are sorted."""
        # Create a list that spans multiple sublists
        skl = SortedKeyList(list(range(100)), key=lambda x: x)
        try:
            skl._check()
        except AssertionError:
            pytest.fail("_check failed on inter-sublist order")


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
def test_add_consistency_with_reference(data):
    """Differential test: __add__ should match reference implementation."""
    skl = SortedKeyList(data, key=lambda x: abs(x))
    
    # Reference: combine and sort by key
    combined = list(skl) + data
    expected = sorted(combined, key=lambda x: abs(x))
    
    result = skl + data
    
    assert list(result) == expected, f"Expected {expected}, got {list(result)}"


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
def test_mul_consistency_with_reference(data):
    """Differential test: __mul__ should match reference implementation."""
    skl = SortedKeyList(data, key=lambda x: abs(x))
    num = st.integers(0, 5).example()
    
    # Reference: repeat and sort
    repeated = []
    for _ in range(num):
        repeated.extend(data)
    expected = sorted(repeated, key=lambda x: abs(x))
    
    result = skl * num
    
    assert list(result) == expected, f"Expected {expected}, got {list(result)}"


@given(st.lists(st.tuples(st.integers(), st.integers()), min_size=0, max_size=30))
def test_reduce_consistency_with_pickle(data):
    """Differential test: __reduce__ should allow full reconstruction."""
    skl = SortedKeyList(data, key=lambda x: x[0])
    
    # Reconstruct using __reduce__
    func, args = skl.__reduce__()
    reconstructed = func(*args)
    
    assert list(reconstructed) == list(skl), "Reconstruction failed"
    assert reconstructed.key == skl.key, "Key mismatch after reconstruction"


@given(st.lists(st.integers(0, 100), min_size=0, max_size=50))
def test_check_invariants_on_random_data(data):
    """Differential test: _check should pass on valid objects built randomly."""
    # Build a valid SortedKeyList
    skl = SortedKeyList(data, key=lambda x: x % 7)
    
    # _check should not raise
    skl._check()


def test_check_empty_list():
    """_check should handle empty list."""
    skl = SortedKeyList([], key=lambda x: x)
    skl._check()


def test_check_single_element():
    """_check should handle single element list."""
    skl = SortedKeyList([42], key=lambda x: -x)
    skl._check()


def test_check_two_elements():
    """_check should handle two element list."""
    skl = SortedKeyList([1, 2], key=lambda x: x)
    skl._check()


def test_add_empty_right_side():
    """__add__ with empty right side should return copy."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: -x)
    result = skl + []
    assert list(result) == [1, 2, 3]


def test_mul_large_number():
    """__mul__ with larger multiplier."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: x)
    result = skl * 3
    assert list(result) == [1, 1, 1, 2, 2, 2, 3, 3, 3]


def test_reduce_preserves_type():
    """__reduce__ should preserve the exact type."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: x)
    func, args = skl.__reduce__()
    reconstructed = func(*args)
    assert type(reconstructed) == type(skl)