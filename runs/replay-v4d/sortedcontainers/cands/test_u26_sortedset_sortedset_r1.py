from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import random
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st
from hypothesis import settings

def test_remove_exact_boundary():
    """Test remove works correctly at exact boundary conditions."""
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.remove(3)
    assert list(ss) == [1, 2, 4, 5]

def test_remove_first_element():
    """Test removing the first element."""
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.remove(1)
    assert list(ss) == [2, 3, 4, 5]

def test_remove_last_element():
    """Test removing the last element."""
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.remove(5)
    assert list(ss) == [1, 2, 3, 4]

def test_remove_single_element_set():
    """Test removing from a single-element set."""
    ss = SortedSet([42])
    ss.remove(42)
    assert len(ss) == 0

def test_difference_update_threshold_boundary():
    """Test difference_update at the threshold boundary (4 * len(values) == len(_set))."""
    # Create a set where 4 * len(values) equals len(_set) exactly
    # If len(_set) = 12 and len(values) = 3, then 4*3 = 12, not greater than 12
    # The bug might use > instead of >= causing wrong code path
    
    # Test case 1: Just below threshold (should use discard loop)
    ss = SortedSet(range(9))  # len=9
    values_to_remove = {7, 8}  # len=2, 4*2=8 < 9
    ss.difference_update(values_to_remove)
    assert list(ss) == list(range(7))
    
    # Test case 2: Exactly at threshold (4*len(values) == len(_set))
    # Need len(_set) to be divisible by 4
    ss = SortedSet(range(12))  # len=12
    values_to_remove = {3, 4, 5}  # len=3, 4*3=12 == 12
    ss.difference_update(values_to_remove)
    assert list(ss) == list(range(3)) + list(range(6, 12))
    
    # Test case 3: Just above threshold (should use clear+update)
    ss = SortedSet(range(13))  # len=13
    values_to_remove = {3, 4, 5}  # len=3, 4*3=12 < 13 (still discard loop)
    # Let's try with more values
    values_to_remove = {3, 4, 5, 6}  # len=4, 4*4=16 > 13
    ss.difference_update(values_to_remove)
    assert list(ss) == list(range(3)) + list(range(7, 13))

def test_difference_update_empty_values():
    """Test difference_update with empty iterable."""
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.difference_update([])
    assert list(ss) == [1, 2, 3, 4, 5]

def test_difference_update_multiple_iterables():
    """Test difference_update with multiple iterables."""
    ss = SortedSet([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    ss.difference_update([1, 2], [8, 9, 10])
    assert list(ss) == [3, 4, 5, 6, 7]

def test_intersection_update_threshold_boundary():
    """Test intersection_update maintains sorted order after operation."""
    ss = SortedSet([5, 4, 3, 2, 1])  # unsorted initially, but SortedSet keeps it sorted
    other = SortedSet([3, 4, 5])
    ss.intersection_update(other)
    assert list(ss) == [3, 4, 5]

def test_symmetric_difference_update_threshold_boundary():
    """Test symmetric_difference_update maintains sorted order after operation."""
    ss = SortedSet([1, 2, 3, 4, 5])
    other = SortedSet([4, 5, 6, 7])
    ss.symmetric_difference_update(other)
    assert list(ss) == [1, 2, 3, 6, 7]

def test_intersection_empty_result():
    """Test intersection resulting in empty set."""
    ss = SortedSet([1, 2, 3])
    result = ss.intersection([4, 5, 6])
    assert len(result) == 0
    assert list(result) == []

def test_differential_random_operations():
    """Differential test comparing SortedSet operations against reference set."""
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    @settings(max_examples=50)
    def test_ops(initial_values):
        ref = set(initial_values)
        ss = SortedSet(initial_values)
        
        for op in ['add', 'remove', 'discard', 'clear']:
            if op == 'add':
                val = st.integers(-100, 100).example()
                if val not in ref:
                    ref.add(val)
                    ss.add(val)
            elif op == 'remove':
                if ref:
                    val = random.choice(list(ref))
                    del ref[val]
                    ss.remove(val)
            elif op == 'discard':
                val = st.integers(-100, 100).example()
                ref.discard(val)
                ss.discard(val)
            else:  # clear
                ref.clear()
                ss.clear()
            
            assert set(ss) == ref, f"Failed after {op} {val}: ss={list(ss)}, ref={ref}"
        
        # Test set operations
        other_ref = set(random.sample(range(-50, 50), min(5, len(ref))))
        other_ss = SortedSet(other_ref)
        
        result_set = ss - other_ref
        result_ss = ss.difference(other_ref)
        assert set(result_ss) == result_set
        
        result_set = ss & other_ref
        result_ss = ss.intersection(other_ref)
        assert set(result_ss) == result_set
        
        result_set = ss ^ other_ref
        result_ss = ss.symmetric_difference(other_ref)
        assert set(result_ss) == result_set
        
        ss_copy = ss.copy()
        assert set(ss_copy) == set(ss)

def test_difference_with_key_function():
    """Test difference methods work correctly with key function."""
    def negate(x):
        return -x
    
    ss = SortedSet([1, 2, 3, 4, 5], key=negate)
    result = ss.difference([3, 4, 5])
    assert list(result) == [1, 2]

def test_symmetric_difference_commutativity():
    """Test that symmetric_difference is commutative."""
    ss1 = SortedSet([1, 2, 3, 4, 5])
    ss2 = SortedSet([4, 5, 6, 7])
    
    result1 = ss1.symmetric_difference(ss2)
    result2 = ss2.symmetric_difference(ss1)
    
    assert set(result1) == set(result2)
    assert list(result1) == list(result2)
