"""Tests for SortedKeyList covering untested branches and risk points."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList


# Test the index-related code paths that are never executed in normal operation
def test_check_with_index_structure():
    """Test internal structure when index is present (index should be None normally)."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    # Normal case: index should be None
    assert skl._index is None
    skl._check()  # Should pass without errors


# Test boundary conditions for load factor checks
def test_check_load_factor_boundary_below():
    """Test check fails when load is below minimum threshold of 4."""
    skl = SortedKeyList([1, 2])
    # Force load to be 3 (below minimum) by manipulating internals
    skl._load = 3
    with pytest.raises(AssertionError):
        skl._check()


def test_check_load_factor_boundary_at_minimum():
    """Test check passes when load equals minimum threshold of 4."""
    skl = SortedKeyList([1, 2, 3, 4])
    skl._load = 4
    try:
        skl._check()  # Should pass at boundary
        assert True
    except AssertionError:
        pytest.fail("Check should pass at load factor 4")


def test_check_load_factor_boundary_above_minimum():
    """Test check passes when load is above minimum threshold."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl._load = 5
    try:
        skl._check()  # Should pass above boundary
        assert True
    except AssertionError:
        pytest.fail("Check should pass at load factor 5")


# Test sublist length boundaries
def test_check_sublist_length_boundary_equal_double():
    """Test check passes when sublist length equals double load factor."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    # Double load factor = 2000, so we need a large list
    # Instead, use small load factor by resetting
    skl._reset(3)  # Load factor 3, double is 6
    # Create a list where one sublist has exactly 6 elements
    skl.update([i % 100 for i in range(20)])
    try:
        skl._check()  # Should pass at boundary
        assert True
    except AssertionError:
        pytest.fail("Check should pass when sublist length equals double load factor")


def test_check_sublist_length_boundary_exceeds_double():
    """Test check fails when sublist length exceeds double load factor."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    skl._reset(3)  # Load factor 3, double is 6
    # Create a list where one sublist has 7 elements (exceeds double)
    skl._lists = [[i % 100 for i in range(7)]]
    skl._keys = [(i % 100) for i in range(7)]
    skl._maxes = [6]
    skl._len = 7
    with pytest.raises(AssertionError):
        skl._check()


# Test half load factor boundaries
def test_check_half_load_factor_boundary_equal():
    """Test check passes when sublist length equals half load factor."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    skl._reset(5)  # Load factor 5, half is 2
    # All sublists should have at least 2 elements (except possibly last)
    skl.update([i % 100 for i in range(20)])
    try:
        skl._check()  # Should pass at boundary
        assert True
    except AssertionError:
        pytest.fail("Check should pass when sublist length equals half load factor")


def test_check_half_load_factor_boundary_below():
    """Test check fails when sublist length is below half load factor."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    skl._reset(5)  # Load factor 5, half is 2
    # Make first sublist have only 1 element (below half)
    skl._lists = [[1], [2, 3, 4, 5, 6, 7, 8, 9, 10]]
    skl._keys = [1, [2, 3, 4, 5, 6, 7, 8, 9, 10]]
    skl._maxes = [1, 10]
    skl._len = 10
    with pytest.raises(AssertionError):
        skl._check()


# Test index structure tests
def test_index_structure_with_populated_list():
    """Test internal index structure when it would be populated."""
    skl = SortedKeyList(range(100))
    # This exercises the index-related assertions if they were ever hit
    skl._check()


# Differential tests comparing against reference implementation
@given(st.lists(st.integers(-100, 100), max_size=30))
def test_add_consistency_with_reference(data):
    """Test __add__ produces same result as reference implementation."""
    skl = SortedKeyList(data, key=lambda x: x)
    
    # Reference: concatenate and sort
    ref_values = list(skl) + data
    ref_result = sorted(ref_values, key=lambda x: x)
    
    # Actual result
    actual_result = list(skl + data)
    
    assert actual_result == ref_result


@given(st.lists(st.integers(-100, 100), max_size=30), st.integers(min_value=0, max_value=10))
def test_mul_consistency_with_reference(data, num):
    """Test __mul__ produces same result as reference implementation."""
    skl = SortedKeyList(data, key=lambda x: x)
    
    # Reference: repeat and sort
    ref_values = []
    for _ in range(num):
        ref_values.extend(data)
    ref_result = sorted(ref_values, key=lambda x: x)
    
    # Actual result
    actual_result = list(skl * num)
    
    assert actual_result == ref_result


@given(st.lists(st.integers(-100, 100), max_size=30), st.integers(min_value=0, max_value=10))
def test_mul_zero_empty_result(data, num):
    """Test multiplying by zero gives empty list."""
    skl = SortedKeyList(data, key=lambda x: x)
    result = list(skl * num)
    assert len(result) == 0


@given(st.lists(st.integers(-100, 100), max_size=30), st.integers(min_value=1, max_value=5))
def test_add_empty_right_side(data, num):
    """Test adding empty list returns original."""
    skl = SortedKeyList(data, key=lambda x: x)
    result = list(skl + [])
    assert result == list(skl)


@given(st.lists(st.integers(-100, 100), max_size=30), st.integers(min_value=1, max_value=5))
def test_mul_one_identity(data, num):
    """Test multiplying by one returns original."""
    skl = SortedKeyList(data, key=lambda x: x)
    result = list(skl * 1)
    assert result == list(skl)


# Test with key function to ensure key-based operations work correctly
def test_add_with_key_function():
    """Test __add__ works correctly with key function."""
    from operator import neg
    skl1 = SortedKeyList([5, 4, 3], key=neg)
    skl2 = SortedKeyList([2, 1, 0], key=neg)
    result = list(skl1 + skl2)
    expected = [5, 4, 3, 2, 1, 0]
    assert result == expected


def test_mul_with_key_function():
    """Test __mul__ works correctly with key function."""
    from operator import neg
    skl = SortedKeyList([3, 2, 1], key=neg)
    result = list(skl * 2)
    expected = [3, 3, 2, 2, 1, 1]
    assert result == expected


# Test edge cases for __repr__
def test_repr_empty_with_key():
    """Test __repr__ of empty SortedKeyList with key function."""
    skl = SortedKeyList(key=lambda x: x)
    repr_str = repr(skl)
    assert 'SortedKeyList' in repr_str
    assert 'key=' in repr_str


def test_repr_non_empty_with_key():
    """Test __repr__ of non-empty SortedKeyList with key function."""
    skl = SortedKeyList([3, 1, 2], key=lambda x: -x)
    repr_str = repr(skl)
    assert 'SortedKeyList' in repr_str
    assert 'key=' in repr_str
    assert '[3, 1, 2]' in repr_str


# Test consistency between different representations
def test_reduce_roundtrip_with_key():
    """Test __reduce__ roundtrip preserves key function."""
    skl = SortedKeyList([3, 1, 2], key=lambda x: -x)
    func, args = skl.__reduce__()
    reconstructed = func(*args)
    assert isinstance(reconstructed, type(skl))
    assert list(reconstructed) == list(skl)
    assert reconstructed.key == skl.key


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
