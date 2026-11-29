"""Tests for SortedKeyList.bisect_key_right, count, copy, index."""
from sortedcontainers import *
from operator import neg
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def test_index_stop_boundary_inclusive():
    """index respects stop boundary inclusively."""
    skl = SortedKeyList([3, 1, 4, 1, 5], key=lambda x: -x)
    assert skl.index(1, stop=4) == 3
    with pytest.raises(ValueError):
        skl.index(1, stop=3)
