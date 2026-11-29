from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_update_single_element():
    """Test update with single element"""
    ss = SortedSet([1, 2, 3])
    ss.update([4])
    assert len(ss) == 4
    assert 4 in ss
