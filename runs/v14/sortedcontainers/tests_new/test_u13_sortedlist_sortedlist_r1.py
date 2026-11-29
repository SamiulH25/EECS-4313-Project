"""Tests for SortedList.irange, __len__, bisect_left, bisect_right"""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList

def test_bisect_left_empty():
    """bisect_left on empty list should return 0 (not 1 per risk point L1187)"""
    sl = SortedList()
    assert sl.bisect_left(100) == 0
