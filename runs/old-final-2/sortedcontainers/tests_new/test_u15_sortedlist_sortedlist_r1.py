"""Tests for SortedList: index, __add__, __iadd__, __mul__, __imul__"""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList
from itertools import chain

def test_index_with_stop_boundary():
    """Test index with stop at boundary."""
    sl = SortedList('abcde')
    assert sl.index('e', stop=5) == 4
    with pytest.raises(ValueError, match='is not in list'):
        sl.index('a', stop=0)
    assert sl.index('d', stop=-1) == 3
