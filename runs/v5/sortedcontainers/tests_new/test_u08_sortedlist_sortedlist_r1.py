from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import copy

def test_contains_found():
    """Test __contains__ when value is in list."""
    sl = SortedList([1, 2, 3])
    assert 2 in sl
    assert 1 in sl
    assert 3 in sl

def test_discard_preserves_order_on_duplicates():
    """Discard should remove one instance and preserve order."""
    sl = SortedList([3, 1, 2, 1, 3, 2])
    sl.discard(2)
    expected = [1, 1, 2, 3, 3]
    assert list(sl) == expected
