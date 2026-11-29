from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList

def test_contains_boundary_at_end():
    """Test __contains__ at various positions including boundaries."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 5 in sl
    assert 1 in sl
    assert 3 in sl
    assert 0 not in sl
    assert 6 not in sl
