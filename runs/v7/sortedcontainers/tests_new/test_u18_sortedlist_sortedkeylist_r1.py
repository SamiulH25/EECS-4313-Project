from sortedcontainers import *
import random
from operator import neg
from sortedcontainers import SortedKeyList
import pytest
from hypothesis import given, strategies as st

def ref_contains(lst, value):
    """Reference contains check."""
    return value in lst

def ref_discard(lst, value):
    """Reference discard."""
    try:
        lst.remove(value)
    except ValueError:
        pass

def ref_remove(lst, value):
    """Reference remove."""
    try:
        lst.remove(value)
    except ValueError:
        raise

class TestSortedKeyListContains:
    """Tests for __contains__ method on SortedKeyList."""

    def test_contains_all_sublists(self):
        """Ensure contains checks all sublists when key matches multiple."""
        skl = SortedKeyList([1, 2, 1, 3, 1, 4], key=lambda x: x % 2)
        assert 1 in skl
        assert 3 in skl
        assert 2 in skl
        assert 4 in skl
        assert 0 not in skl
