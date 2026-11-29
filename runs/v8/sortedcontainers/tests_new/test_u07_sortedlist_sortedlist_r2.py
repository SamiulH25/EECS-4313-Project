from sortedcontainers import *
from sortedcontainers import SortedList, SortedKeyList
import pytest
import hypothesis
from hypothesis import given, strategies as st

def test_bisect_left_after_clear():
    """Verify bisect works correctly after clear()."""
    sl = SortedList([1, 3, 5])
    sl.clear()
    assert sl.bisect_left(0) == 0
    assert sl.bisect_left(1) == 0
    assert sl.bisect_left(2) == 0
