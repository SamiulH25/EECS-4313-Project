"""Test SortedList.__contains__ - bug: wrong condition on _maxes check"""
import pytest
import sortedcontainers
from sortedcontainers import SortedList

def test_contains_single_list():
    """Test __contains__ when there's only one internal list (_maxes is empty)."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 3 in sl, '3 should be in [1,2,3,4,5]'
    assert 10 not in sl, '10 should not be in [1,2,3,4,5]'

def test_contains_one_element():
    """Test __contains__ with single element."""
    sl = SortedList([5])
    assert 5 in sl
    assert 3 not in sl

def test_contains_two_lists():
    """Test __contains__ with multiple internal lists."""
    sl = SortedList()
    sl.add(1)
    sl.add(10)
    sl.add(5)
    sl.add(20)
    assert 5 in sl
    assert 15 not in sl
    assert 1 in sl
    assert 20 in sl

def test_contains_many_lists():
    """Test __contains__ with many internal lists."""
    sl = SortedList(range(100))
    assert 50 in sl
    assert 99 in sl
    assert 0 in sl
    assert 100 not in sl

def test_contains_duplicates():
    """Test __contains__ with duplicate values."""
    sl = SortedList([1, 1, 1, 2, 2])
    assert 1 in sl
    assert 2 in sl
    assert 3 not in sl

def test_contains_negative():
    """Test __contains__ with negative numbers."""
    sl = SortedList([-5, -1, 0, 1, 5])
    assert -1 in sl
    assert -10 not in sl
    assert 0 in sl

def test_contains_float():
    """Test __contains__ with floats."""
    sl = SortedList([1.0, 2.5, 3.0])
    assert 2.5 in sl
    assert 2.0 not in sl

def test_contains_string():
    """Test __contains__ with strings."""
    sl = SortedList(['a', 'b', 'c'])
    assert 'b' in sl
    assert 'z' not in sl

def test_contains_after_insert():
    """Test __contains__ after inserting."""
    sl = SortedList([1, 2, 3])
    sl.add(2)
    assert 2 in sl

def test_contains_after_remove():
    """Test __contains__ after removing."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.remove(3)
    assert 3 not in sl
    assert 2 in sl
    assert 4 in sl
