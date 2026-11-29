from sortedcontainers import *
from operator import neg
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedKeyList

def test_index_with_key_function_and_bounds():
    """Test index with key function respects start/stop bounds."""
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    assert skl.index(3) == 2
    with pytest.raises(ValueError):
        skl.index(3, start=3)
    with pytest.raises(ValueError):
        skl.index(3, stop=2)
