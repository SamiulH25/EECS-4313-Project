"""Tests for SortedList.index, __add__, __iadd__, __mul__, __imul__."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import random

def test_index_duplicates_with_range():
    """Test index with range finds first occurrence in range."""
    sl = SortedList(['a', 'a', 'a', 'b', 'b'])
    assert sl.index('a', start=1, stop=4) == 1
    assert sl.index('a', start=2, stop=4) == 2
    assert sl.index('a', start=3, stop=5) == 3
