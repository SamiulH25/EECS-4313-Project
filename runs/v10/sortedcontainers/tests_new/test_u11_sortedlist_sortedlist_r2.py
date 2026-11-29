from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_delitem_slice_boundary_partial():
    """Test that delitem slice partial deletion at boundary works correctly."""
    sl = SortedList(range(10))
    del sl[:5]
    assert list(sl) == [5, 6, 7, 8, 9]
