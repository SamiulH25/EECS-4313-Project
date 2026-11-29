from sortedcontainers import *
import random
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_remove_exact_boundary():
    """Test remove at exact boundary of set membership."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert ss.remove(5) is None
    assert len(ss) == 4
    assert 5 not in ss

def test_remove_first_element():
    """Test remove first element from set."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert ss.remove(1) is None
    assert len(ss) == 4
    assert 1 not in ss

def test_remove_middle_element():
    """Test remove middle element from set."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert ss.remove(3) is None
    assert len(ss) == 4
    assert 3 not in ss

def test_difference_update_threshold_below():
    """Test difference_update when values count is below threshold (uses discard loop)."""
    ss = SortedSet(range(100))
    values_to_remove = list(range(10))
    result = ss.difference_update(values_to_remove)
    assert result is ss
    assert len(ss) == 90
    assert all((v not in ss for v in values_to_remove))
    assert all((v in ss for v in range(10, 100)))

def test_difference_update_threshold_at_boundary():
    """Test difference_update when values count equals threshold (boundary case)."""
    ss = SortedSet(range(100))
    values_to_remove = list(range(25))
    result = ss.difference_update(values_to_remove)
    assert result is ss
    assert len(ss) == 75
    assert all((v not in ss for v in values_to_remove))
    assert all((v in ss for v in range(25, 100)))

def test_difference_update_threshold_above():
    """Test difference_update when values count is above threshold (uses rehash)."""
    ss = SortedSet(range(100))
    values_to_remove = list(range(26))
    result = ss.difference_update(values_to_remove)
    assert result is ss
    assert len(ss) == 74
    assert all((v not in ss for v in values_to_remove))
    assert all((v in ss for v in range(26, 100)))

def test_difference_update_with_large_iterable():
    """Test difference_update with many values to remove."""
    ss = SortedSet(range(1000))
    values_to_remove = list(range(500, 1000))
    result = ss.difference_update(values_to_remove)
    assert result is ss
    assert len(ss) == 500
    assert all((v not in ss for v in values_to_remove))
    assert all((v in ss for v in range(0, 500)))
