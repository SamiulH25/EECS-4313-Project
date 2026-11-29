"""Tests for SortedSet focusing on risk points in __init__, _fromset, key, 
__contains__, __getitem__, and __delitem__."""
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet


def test_init_empty():
    """Test initialization with no arguments."""
    ss = SortedSet()
    assert len(ss) == 0
    assert list(ss) == []


def test_init_with_iterable():
    """Test initialization from iterable - values should be sorted."""
    ss = SortedSet([3, 1, 2, 5, 4])
    assert list(ss) == [1, 2, 3, 4, 5]


def test_init_key_present():
    """Test init with key function present - order by key."""
    def negate(x):
        return -x
    
    ss = SortedSet([3, 1, 2, 5, 4], key=negate)
    assert list(ss) == [5, 4, 3, 2, 1]
    assert ss.key is negate


def test_init_key_absent():
    """Test init without key argument - key should be None."""
    ss = SortedSet([3, 1, 2, 5, 4])
    assert ss.key is None


def test_init_with_iterable_none():
    """Test that iterable=None doesn't cause issues."""
    ss = SortedSet(iterable=None)
    assert len(ss) == 0


def test_init_with_iterable_not_none():
    """Test that iterable not None properly populates set."""
    ss = SortedSet(iterable=[7, 3, 9])
    assert len(ss) == 3
    assert 7 in ss
    assert 3 in ss
    assert 9 in ss


def test_fromset():
    """Test _fromset classmethod creates proper sorted set."""
    original_set = {3, 1, 2, 5, 4}
    ss = SortedSet._fromset(original_set)
    assert len(ss) == 5
    assert list(ss) == [1, 2, 3, 4, 5]


def test_contains_true():
    """Test __contains__ returns True for existing value."""
    ss = SortedSet([1, 2, 3])
    assert 2 in ss


def test_contains_false():
    """Test __contains__ returns False for non-existing value."""
    ss = SortedSet([1, 2, 3])
    assert 4 not in ss


def test_contains_bug_value_not_in_set():
    """Critical: __contains__ uses 'value not in self._set' which is inverted."""
    ss = SortedSet([1, 2, 3])
    # If bug exists (value not in self._set), this would fail
    # because the logic is inverted
    result = 2 in ss
    assert result is True, "__contains__ should return True for existing value"
    
    result = 4 in ss
    assert result is False, "__contains__ should return False for non-existing value"


def test_getitem_positive_index():
    """Test __getitem__ with positive index."""
    ss = SortedSet('abcde')
    assert ss[2] == 'c'


def test_getitem_negative_index():
    """Test __getitem__ with negative index."""
    ss = SortedSet('abcde')
    assert ss[-1] == 'e'


def test_getitem_slice():
    """Test __getitem__ with slice."""
    ss = SortedSet('abcde')
    assert ss[2:5] == ['c', 'd', 'e']


def test_delitem_single():
    """Test __delitem__ removes single element."""
    ss = SortedSet('abcde')
    del ss[2]
    assert list(ss) == ['a', 'b', 'd', 'e']


def test_delitem_slice():
    """Test __delitem__ with slice removes range."""
    ss = SortedSet('abcde')
    del ss[:2]
    assert list(ss) == ['d', 'e']


def test_differential_init_vs_reference():
    """Differential test: compare SortedSet init against Python's sorted()."""
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_case(data):
        expected = sorted(set(data))
        actual = SortedSet(data)
        assert list(actual) == expected
    
    test_case(None)  # Run once to trigger


def test_differential_contains_vs_reference():
    """Differential test: __contains__ vs Python's 'in' operator."""
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_case(values):
        if not values:
            return
        ss = SortedSet(values)
        for val in values + [-1, 0, 100]:
            python_result = val in set(values)
            sorted_result = val in ss
            assert python_result == sorted_result, f"Contains mismatch for {val}"
    
    test_case(None)


def test_metamorphic_insert_remove_order():
    """Metamorphic: insert then remove should restore state regardless of order."""
    base_values = [5, 3, 8, 1, 9, 2]
    
    @given(st.sampled_from([list(base_values), reversed(base_values)]))
    def test_case(initial_order):
        ss = SortedSet(initial_order)
        # Remove all elements in some order
        items_to_remove = list(ss)
        random_order = items_to_remove[::-1]
        
        for item in random_order:
            if item in ss:
                ss.remove(item)
        
        assert len(ss) == 0
    
    test_case(None)


def test_boundary_empty_operations():
    """Test operations on empty set at boundaries."""
    ss = SortedSet()
    
    # Contains on empty
    assert 1 not in ss
    
    # Getitem on empty should raise
    with pytest.raises(IndexError):
        _ = ss[0]
    
    # Delitem on empty should raise
    with pytest.raises(IndexError):
        del ss[0]
