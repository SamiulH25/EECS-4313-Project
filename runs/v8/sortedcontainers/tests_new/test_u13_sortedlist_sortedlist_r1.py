"""Tests for SortedList.irange, __len__, bisect_left, and bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_bisect_left_empty():
    """bisect_left on empty list should return 0."""
    sl = SortedList()
    assert sl.bisect_left(5) == 0
