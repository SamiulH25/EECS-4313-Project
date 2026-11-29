"""Test suite for SortedKeyList.bisect_key_right, count, copy, index."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedKeyList

def test_index_value_at_stop_exclusive():
    """index should not find value if only within [start, stop) range."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    with pytest.raises(ValueError):
        skl.index(5, stop=4)
