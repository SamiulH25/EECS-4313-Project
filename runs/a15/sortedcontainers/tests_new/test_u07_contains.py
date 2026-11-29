from sortedcontainers import *
from sortedcontainers import SortedList

def test_contains_single():
    """Test contains on single element."""
    s = SortedList([1])
    assert 1 in s
    assert 2 not in s

def test_contains_multiple():
    """Test contains on multiple elements."""
    s = SortedList([1, 2, 3, 4, 5])
    assert 3 in s
    assert 0 not in s
    assert 6 not in s

def test_contains_boundary():
    """Test contains at boundaries."""
    s = SortedList([])
    assert not 5 in s
    s = SortedList([5])
    assert 5 in s
    assert 4 not in s
    assert 6 not in s

def test_contains_negative():
    """Test contains with negative values."""
    s = SortedList([-5, -3, -1, 0, 1, 3, 5])
    assert -3 in s
    assert -4 not in s

def test_contains_float():
    """Test contains with float values."""
    s = SortedList([1.5, 2.5, 3.5])
    assert 2.5 in s
    assert 2.4 not in s

def test_contains_after_operations():
    """Test contains after various operations."""
    s = SortedList([1, 3, 5])
    s.add(2)
    assert 2 in s
    assert 4 not in s
    s.remove(3)
    assert 3 not in s
    assert 2 in s
