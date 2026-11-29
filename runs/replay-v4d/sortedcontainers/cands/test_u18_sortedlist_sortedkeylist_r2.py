"""Tests for SortedKeyList __contains__, discard, remove with key function."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from hypothesis import settings
from sortedcontainers import SortedKeyList


def test_contains_with_duplicates_and_key():
    """Test that __contains__ correctly finds duplicates when using a key function."""
    skl = SortedKeyList([1, 1, 1], key=lambda x: x * 2)
    assert 1 in skl
    assert len(skl) == 3


def test_discard_one_of_multiple_with_key():
    """Test discard removes only one instance of duplicate value."""
    skl = SortedKeyList([1, 1, 1], key=lambda x: x * 2)
    skl.discard(1)
    assert len(skl) == 2
    assert 1 in skl


def test_remove_all_duplicates_with_key():
    """Test remove works correctly with duplicates and key function."""
    skl = SortedKeyList([1, 1, 1], key=lambda x: x * 2)
    skl.remove(1)
    assert len(skl) == 2
    assert 1 in skl


def test_discard_then_contains_boundary():
    """Test discard followed by contains at boundary conditions."""
    skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: -x)
    # After sorting by negation: [5, 4, 3, 2, 1]
    skl.discard(3)
    assert 3 not in skl
    assert len(skl) == 4


def test_remove_not_found_raises_with_key():
    """Test that remove raises ValueError for non-existent value with key."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: x % 10)
    with pytest.raises(ValueError):
        skl.remove(99)


def test_discard_nonexistent_no_error_with_key():
    """Test discard does nothing for non-existent value with key."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: x % 10)
    original_len = len(skl)
    skl.discard(99)
    assert len(skl) == original_len
    assert 99 not in skl


def test_contains_empty_list_with_key():
    """Test __contains__ on empty list with key function."""
    skl = SortedKeyList(key=lambda x: x)
    assert 1 not in skl
    assert len(skl) == 0


def test_remove_preserves_sort_order_with_key():
    """Test that remove maintains sorted order with key function."""
    skl = SortedKeyList([3, 1, 4, 1, 5, 9, 2, 6], key=lambda x: x)
    skl.remove(4)
    result = list(skl)
    assert result == sorted(result)


def test_discard_preserves_sort_order_with_key():
    """Test that discard maintains sorted order with key function."""
    skl = SortedKeyList([3, 1, 4, 1, 5, 9, 2, 6], key=lambda x: x)
    skl.discard(5)
    result = list(skl)
    assert result == sorted(result)


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=20))
@settings(max_examples=50)
def test_contains_consistency_random(data):
    """Differential test: compare __contains__ with set membership."""
    skl = SortedKeyList(data, key=lambda x: x)
    expected_set = set(data)
    for item in data:
        if item in expected_set:
            assert item in skl
        else:
            assert item not in skl


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=20))
@settings(max_examples=50)
def test_discard_removes_correctly_random(data):
    """Differential test: discard should remove exactly one instance."""
    skl = SortedKeyList(data, key=lambda x: x)
    ref = list(skl)
    for item in ref:
        skl.discard(item)
        assert item not in skl or (item in ref and ref.count(item) == 1)
        # Verify we can't discard the same item again without it being there
        try:
            skl.discard(item)
        except ValueError:
            pass


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=20))
@settings(max_examples=50)
def test_remove_removes_correctly_random(data):
    """Differential test: remove should remove exactly one instance and raise if not found."""
    skl = SortedKeyList(data, key=lambda x: x)
    ref = list(skl)
    for item in ref:
        skl.remove(item)
        assert item not in skl
        # Try to remove again - should fail
        try:
            skl.remove(item)
            assert False, f"Should have raised ValueError for {item}"
        except ValueError:
            pass


def test_remove_last_element_with_key():
    """Test removing the last element with key function."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: -x)
    # Sorted by negation: [3, 2, 1]
    skl.remove(3)
    assert list(skl) == [2, 1]


def test_discard_last_element_with_key():
    """Test discarding the last element with key function."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: -x)
    # Sorted by negation: [3, 2, 1]
    skl.discard(3)
    assert list(skl) == [2, 1]


def test_contains_first_element_with_key():
    """Test __contains__ for first element with key function."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: -x)
    # Sorted by negation: [3, 2, 1]
    assert 3 in skl
    assert 1 in skl


def test_remove_middle_element_with_key():
    """Test removing middle element with key function."""
    skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: -x)
    # Sorted by negation: [5, 4, 3, 2, 1]
    skl.remove(3)
    assert list(skl) == [5, 4, 2, 1]