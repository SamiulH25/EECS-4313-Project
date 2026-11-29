from sortedcontainers import *
import pytest
from sortedcontainers import SortedSet

def test_count_returns_one_for_existing_value():
    """Test count returns 1 for values that exist (L400 risk point - should return 1, not always 1)."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(1) == 1
    assert ss.count(2) == 1
    assert ss.count(3) == 1
    assert ss.count(0) == 0
    assert ss.count(4) == 0
    assert ss.count(100) == 0

def test_count_edge_cases():
    """Additional boundary tests for count method."""
    empty = SortedSet()
    assert empty.count(1) == 0
    assert empty.count('x') == 0
    single = SortedSet([42])
    assert single.count(42) == 1
    assert single.count(99) == 0
