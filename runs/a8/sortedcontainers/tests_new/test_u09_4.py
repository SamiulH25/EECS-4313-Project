from sortedcontainers import *
from sortedcontainers import SortedList

def test_contains_single_sublist():
    """Test that __contains__ works with a single sublist (no _maxes)."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 3 in sl, '3 should be in sl'
    assert 1 in sl, '1 should be in sl'
    assert 5 in sl, '5 should be in sl'
    assert 0 not in sl, '0 should not be in sl'
    assert 6 not in sl, '6 should not be in sl'

def test_contains_multiple_sublists():
    """Test that __contains__ works with multiple sublists (has _maxes)."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert 5 in sl, '5 should be in sl'
    assert 1 in sl, '1 should be in sl'
    assert 10 in sl, '10 should be in sl'
    assert 0 not in sl, '0 should not be in sl'
    assert 11 not in sl, '11 should not be in sl'

def test_contains_large_gap():
    """Test that __contains__ works with large gaps between sublists."""
    sl = SortedList([1, 2, 3, 100, 101, 102])
    assert 2 in sl, '2 should be in sl'
    assert 100 in sl, '100 should be in sl'
    assert 50 not in sl, '50 should not be in sl'

def test_contains_exact_boundary():
    """Test that __contains__ works at boundaries of sublists."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert 3 in sl, '3 should be in sl'
    assert 5 in sl, '5 should be in sl'
    assert 7 in sl, '7 should be in sl'
    assert 10 in sl, '10 should be in sl'
