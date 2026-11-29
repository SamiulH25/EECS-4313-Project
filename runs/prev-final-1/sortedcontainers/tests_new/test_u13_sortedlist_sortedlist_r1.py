"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList
import random

class TestDifferential:
    """Differential tests comparing SortedList to reference implementation."""

    def test_bisect_empty_vs_stdlib(self):
        """bisect on empty list should match stdlib."""
        import bisect
        sl = SortedList()
        for val in range(-100, 101):
            sl_left = sl.bisect_left(val)
            std_left = bisect.bisect_left([], val)
            assert sl_left == std_left, f'bisect_left empty mismatch at {val}: {sl_left} vs {std_left}'
            sl_right = sl.bisect_right(val)
            std_right = bisect.bisect_right([], val)
            assert sl_right == std_right, f'bisect_right empty mismatch at {val}: {sl_right} vs {std_right}'
