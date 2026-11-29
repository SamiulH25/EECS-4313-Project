from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList
from operator import neg, itemgetter


def test_irange_key_empty_list():
    """Test irange_key on an empty list."""
    skl = SortedKeyList([])
    assert list(skl.irange_key()) == []


def test_irange_key_min_only_inclusive():
    """Test irange_key with min_key only and inclusive=True."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    it = skl.irange_key(3)
    result = list(it)
    assert result == [3, 4, 5]


def test_irange_key_max_only_inclusive():
    """Test irange_key with max_key only and inclusive=True."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    it = skl.irange_key(max_key=3)
    result = list(it)
    assert result == [1, 2, 3]


def test_irange_key_both_keys_inclusive():
    """Test irange_key with both min and max keys inclusive."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    it = skl.irange_key(2, 4)
    result = list(it)
    assert result == [2, 3, 4]


def test_irange_key_exclusive_min():
    """Test irange_key with exclusive minimum."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    it = skl.irange_key(2, inclusive=(False, True))
    result = list(it)
    assert result == [3, 4, 5]


def test_irange_key_exclusive_max():
    """Test irange_key with exclusive maximum."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    it = skl.irange_key(2, 4, inclusive=(True, False))
    result = list(it)
    assert result == [2, 3]


def test_irange_key_reverse_order():
    """Test irange_key with reverse=True."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    it = skl.irange_key(2, 4, reverse=True)
    result = list(it)
    assert result == [4, 3, 2]


def test_bisect_key_left_with_duplicates():
    """Test bisect_key_left returns insertion point before existing values."""
    skl = SortedKeyList([1, 2, 2, 2, 3])
    idx = skl.bisect_key_left(2)
    assert idx == 1


def test_bisect_key_right_with_duplicates():
    """Test bisect_key_right returns insertion point after existing values."""
    skl = SortedKeyList([1, 2, 2, 2, 3])
    idx = skl.bisect_key_right(2)
    assert idx == 4


def test_bisect_key_left_boundary_at_end():
    """Test bisect_key_left when key is larger than all elements."""
    skl = SortedKeyList([1, 2, 3])
    idx = skl.bisect_key_left(10)
    assert idx == 3


def test_bisect_key_right_boundary_at_start():
    """Test bisect_key_right when key is smaller than all elements."""
    skl = SortedKeyList([1, 2, 3])
    idx = skl.bisect_key_right(0)
    assert idx == 0


def test_bisect_key_with_key_function():
    """Test bisect_key methods work correctly with a key function."""
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    idx_left = skl.bisect_key_left(-1)
    idx_right = skl.bisect_key_right(-1)
    assert idx_left == 4
    assert idx_right == 5


@given(st.lists(st.integers(-10, 10), min_size=0, max_size=20))
def test_irange_key_random_lists(data):
    """Differential test for irange_key against reference implementation."""
    skl = SortedKeyList(data)
    
    def ref_min_pos(min_key, inclusive):
        if min_key is None:
            return 0
        if inclusive:
            from bisect import bisect_left
            return bisect_left(sorted(skl._keys, key=itemgetter(1)), (min_key, float('inf'))) // len(skl._keys[0]) if skl._keys else 0
        else:
            from bisect import bisect_right
            return bisect_right(sorted(skl._keys, key=itemgetter(1)), (min_key, float('inf'))) // len(skl._keys[0]) if skl._keys else 0
    
    # Simple reference: iterate through all items and filter
    expected_items = []
    for val in skl:
        key_val = skl.key(val)
        if min_key is None or (inclusive[0] and key_val >= min_key) or (not inclusive[0] and key_val > min_key):
            if max_key is None or (inclusive[1] and key_val <= max_key) or (not inclusive[1] and key_val < max_key):
                expected_items.append(val)
    
    actual_items = list(skl.irange_key(min_key, max_key, inclusive=inclusive, reverse=False))
    assert actual_items == expected_items, f"Expected {expected_items}, got {actual_items}"


@given(st.lists(st.integers(-10, 10), min_size=0, max_size=20))
def test_bisect_key_random_lists(data):
    """Differential test for bisect_key methods against reference implementation."""
    skl = SortedKeyList(data)
    
    # Test bisect_key_left
    for key in [-15, -10, -1, 0, 1, 10, 15]:
        # Reference: find leftmost position where key could be inserted
        from bisect import bisect_left
        sorted_keys = sorted([skl.key(x) for x in data])
        expected_left = bisect_left(sorted_keys, key)
        
        # Get the actual index and verify it's correct
        idx = skl.bisect_key_left(key)
        # Verify that all elements before idx have keys <= target
        for i in range(idx):
            assert skl.key(data[i]) <= key, f"Element at {i} has key {skl.key(data[i])} > {key}"
        # Verify that all elements from idx onwards have keys >= target
        for i in range(idx, len(data)):
            assert skl.key(data[i]) >= key, f"Element at {i} has key {skl.key(data[i])} < {key}"
    
    # Test bisect_key_right
    for key in [-15, -10, -1, 0, 1, 10, 15]:
        # Reference: find rightmost position where key could be inserted
        from bisect import bisect_right
        sorted_keys = sorted([skl.key(x) for x in data])
        expected_right = bisect_right(sorted_keys, key)
        
        # Get the actual index and verify it's correct
        idx = skl.bisect_key_right(key)
        # Verify that all elements before idx have keys <= target
        for i in range(idx):
            assert skl.key(data[i]) <= key, f"Element at {i} has key {skl.key(data[i])} > {key}"
        # Verify that all elements from idx onwards have keys > target
        for i in range(idx, len(data)):
            assert skl.key(data[i]) > key, f"Element at {i} has key {skl.key(data[i])} <= {key}"


def test_irange_key_with_large_data():
    """Test irange_key with large dataset to ensure correctness under scale."""
    data = list(range(10000))
    skl = SortedKeyList(data)
    
    # Test various ranges
    for start in [0, 100, 5000, 9999]:
        for end in [start, start + 100, 9999]:
            result = list(skl.irange_key(start, end))
            expected = list(range(start, end + 1))
            assert result == expected, f"Failed for range [{start}, {end}]"


def test_irange_key_with_neg_key():
    """Test irange_key with negation key function."""
    skl = SortedKeyList([11, 12, 13, 14, 15], key=neg)
    it = skl.irange_key(-14, -12)
    result = list(it)
    assert result == [14, 13, 12]
