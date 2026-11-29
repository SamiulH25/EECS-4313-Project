from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
from itertools import chain


def test_update_boundary_len_equals_4_times_load():
    """Test update when len(values) * 4 == self._len (boundary case for >=)."""
    sl = SortedList()
    sl._reset(100)  # Set load factor to 100
    # We need len(values) * 4 == self._len. So if values has 5 items, len(values)*4 = 20.
    # We set initial list to have 20 items.
    initial = list(range(20))
    sl.update(initial)
    assert sl._len == 20
    assert sl == initial
    
    # Now add 5 more items; len(values)=5, 5*4=20 == self._len, should trigger rebuild
    new_values = [100, 101, 102, 103, 104]
    sl.update(new_values)
    assert len(sl) == 25
    expected = sorted(chain(initial, new_values))
    assert sl == expected


def test_update_boundary_len_less_than_4_times_load():
    """Test update when len(values) * 4 < self._len (should NOT trigger rebuild)."""
    sl = SortedList()
    sl._reset(100)
    # Initial with 20 items
    initial = list(range(20))
    sl.update(initial)
    assert sl._len == 20
    
    # Add 4 items: 4*4=16 < 20, should not rebuild
    new_values = [100, 101, 102, 103]
    sl.update(new_values)
    assert len(sl) == 24
    expected = sorted(chain(initial, new_values))
    assert sl == expected


def test_update_boundary_len_greater_than_4_times_load():
    """Test update when len(values) * 4 > self._len (should trigger rebuild)."""
    sl = SortedList()
    sl._reset(100)
    # Initial with 20 items
    initial = list(range(20))
    sl.update(initial)
    assert sl._len == 20
    
    # Add 6 items: 6*4=24 > 20, should trigger rebuild
    new_values = [100, 101, 102, 103, 104, 105]
    sl.update(new_values)
    assert len(sl) == 26
    expected = sorted(chain(initial, new_values))
    assert sl == expected


def test_discard_value_not_in_list():
    """Test discard on value not in list does nothing."""
    sl = SortedList([1, 2, 3])
    original_len = len(sl)
    sl.discard(999)
    assert len(sl) == original_len
    assert 999 not in sl


def test_discard_value_in_list():
    """Test discard removes value from list."""
    sl = SortedList([1, 2, 3, 2, 1])
    sl.discard(2)
    assert 2 not in sl
    assert len(sl) == 3
    assert sl == SortedList([1, 1, 3])


def test_remove_value_not_in_list_raises():
    """Test remove raises ValueError when value not in list."""
    sl = SortedList([1, 2, 3])
    with pytest.raises(ValueError):
        sl.remove(999)


def test_remove_value_in_list():
    """Test remove removes value from list."""
    sl = SortedList([1, 2, 3, 2, 1])
    sl.remove(2)
    assert 2 not in sl
    assert len(sl) == 3
    assert sl == SortedList([1, 1, 3])


def test_contains_with_maxes_empty():
    """Test __contains__ when _maxes is empty (single sublist)."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 3 in sl
    assert 1 in sl
    assert 5 in sl
    assert 0 not in sl
    assert 6 not in sl


def test_contains_with_maxes_multi_sublist():
    """Test __contains__ when _maxes has multiple sublists."""
    sl = SortedList(range(10000))  # Creates multiple sublists
    assert 0 in sl
    assert 5000 in sl
    assert 9999 in sl
    assert -1 not in sl
    assert 10000 not in sl


def test_differential_update_random_small():
    """Differential test comparing SortedList.update against reference model."""
    
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_case(values):
        ref = sorted(values)
        sl = SortedList()
        
        # Clear any existing state
        sl.clear()
        
        sl.update(values)
        
        assert sl == ref
    
    test_case()


def test_differential_operations_sequence():
    """Differential test with sequence of operations."""
    
    @given(st.lists(st.integers(-50, 50), min_size=2, max_size=20))
    def test_case(initial_values):
        ref = sorted(initial_values)
        sl = SortedList()
        
        sl.update(initial_values)
        
        # Test contains
        for v in ref:
            assert v in sl, f"Expected {v} in sl but it's not"
        for v in range(-100, 100):
            if v not in ref:
                assert v not in sl, f"Expected {v} not in sl but it is"
        
        # Test count
        for v in ref:
            expected_count = ref.count(v)
            assert sl.count(v) == expected_count, f"Count mismatch for {v}: got {sl.count(v)}, expected {expected_count}"
        
        # Test remove and rebuild reference
        removed_items = []
        while len(ref) > 0:
            v = ref[0]
            sl.remove(v)
            removed_items.append(v)
            ref.pop(0)
        
        assert len(sl) == 0
    
    test_case()


def test_update_single_element_list():
    """Test update with a single element list."""
    sl = SortedList()
    sl.update([42])
    assert sl == [42]
    assert len(sl) == 1


def test_update_empty_list():
    """Test update with an empty list."""
    sl = SortedList([1, 2, 3])
    sl.update([])
    assert sl == [1, 2, 3]
    assert len(sl) == 3


def test_discard_multiple_occurrences_removes_one():
    """Test that discard removes only one occurrence of a value."""
    sl = SortedList([1, 2, 2, 2, 3])
    sl.discard(2)
    assert sl == SortedList([1, 2, 2, 3])
    assert sl.count(2) == 2


def test_remove_from_middle_of_list():
    """Test remove works correctly for middle elements."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.remove(3)
    assert sl == SortedList([1, 2, 4, 5])


def test_remove_first_and_last_elements():
    """Test remove works for first and last elements."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.remove(1)
    sl.remove(5)
    assert sl == SortedList([2, 3, 4])
