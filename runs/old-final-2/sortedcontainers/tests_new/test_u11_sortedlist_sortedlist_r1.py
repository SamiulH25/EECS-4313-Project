from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, settings, strategies as st

def test_delitem_slice_large_optimization():
    """Test slice deletion when large (should use clear+update)."""
    sl = SortedList(range(1000))
    del sl[0:50]
    expected = list(range(1000))
    expected[0:50] = []
    assert list(sl) == expected
