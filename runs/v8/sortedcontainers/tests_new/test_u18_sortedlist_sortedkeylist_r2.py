from sortedcontainers import *
from operator import neg, itemgetter
import pytest
import hypothesis
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def test_remove_nonexistent_raises():
    """Test remove raises ValueError for non-existent value."""
    skl = SortedKeyList([1, 2, 3], key=lambda x: x % 3)
    with pytest.raises(ValueError):
        skl.remove(5)

def test_contains_multiple_elements_same_key_function():
    """Test __contains__ with multiple elements sharing the same key."""
    skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x % 3)
    assert 1 in skl
    assert 4 in skl
    assert 2 in skl
    assert 3 in skl
    assert 5 in skl
    assert 6 not in skl
