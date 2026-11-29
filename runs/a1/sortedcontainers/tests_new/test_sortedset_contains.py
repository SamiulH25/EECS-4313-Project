"""Test SortedSet.__contains__ - bug: wrong condition on _maxes check"""
import pytest
import sortedcontainers
from sortedcontainers import SortedSet

def test_contains_single_list():
    """Test __contains__ when there's only one internal list."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert 3 in ss, '3 should be in [1,2,3,4,5]'
    assert 10 not in ss, '10 should not be in [1,2,3,4,5]'

def test_contains_empty():
    """Test __contains__ on empty set."""
    ss = SortedSet()
    assert 5 not in ss

def test_contains_one_element():
    """Test __contains__ with single element."""
    ss = SortedSet([5])
    assert 5 in ss
    assert 3 not in ss

def test_contains_two_lists():
    """Test __contains__ with multiple internal lists."""
    ss = SortedSet()
    ss.add(1)
    ss.add(10)
    ss.add(5)
    ss.add(20)
    assert 5 in ss
    assert 15 not in ss
    assert 1 in ss
    assert 20 in ss

def test_contains_many_lists():
    """Test __contains__ with many internal lists."""
    ss = SortedSet(range(100))
    assert 50 in ss
    assert 99 in ss
    assert 0 in ss
    assert 100 not in ss

def test_contains_duplicates():
    """Test __contains__ - sets don't have duplicates."""
    ss = SortedSet([1, 1, 1, 2, 2])
    assert 1 in ss
    assert 2 in ss
    assert 3 not in ss

def test_contains_negative():
    """Test __contains__ with negative numbers."""
    ss = SortedSet([-5, -1, 0, 1, 5])
    assert -1 in ss
    assert -10 not in ss
    assert 0 in ss

def test_contains_float():
    """Test __contains__ with floats."""
    ss = SortedSet([1.0, 2.5, 3.0])
    assert 2.5 in ss
    assert 2.0 not in ss

def test_contains_string():
    """Test __contains__ with strings."""
    ss = SortedSet(['a', 'b', 'c'])
    assert 'b' in ss
    assert 'z' not in ss

def test_contains_large_value():
    """Test __contains__ with large value."""
    ss = SortedSet([1, 2, 3])
    assert 1000000 not in ss

def test_contains_after_add():
    """Test __contains__ after adding."""
    ss = SortedSet([1, 2, 3])
    ss.add(2)
    assert 2 in ss

def test_contains_after_discard():
    """Test __contains__ after discarding."""
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.discard(3)
    assert 3 not in ss
    assert 2 in ss
    assert 4 in ss
