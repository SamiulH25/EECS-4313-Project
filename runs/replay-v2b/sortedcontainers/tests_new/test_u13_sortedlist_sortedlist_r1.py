from sortedcontainers import *
import random
from sortedcontainers import SortedList
from hypothesis import given, strategies as st
import pytest

def test_bisect_left_empty():
    """bisect_left on empty list should return 0."""
    sl = SortedList()
    idx = sl.bisect_left(5)
    assert idx == 0
