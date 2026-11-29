from sortedcontainers import *
'Tests for SortedKeyList.__contains__, discard, remove methods.'
import pytest
from hypothesis import given, strategies as st
from operator import neg, itemgetter
from sortedcontainers import SortedKeyList

def contains_ref(lst, value, key=None):
    """Reference __contains__ implementation."""
    if not lst:
        return False
    for item in lst:
        if key:
            if key(item) == key(value):
                return item == value
        elif item == value:
            return True
    return False

def discard_ref(lst, value, key=None):
    """Reference discard implementation."""
    for i, item in enumerate(lst):
        if key:
            if key(item) == key(value):
                del lst[i]
                return
        elif item == value:
            del lst[i]
            return

def remove_ref(lst, value, key=None):
    """Reference remove implementation."""
    for i, item in enumerate(lst):
        if key:
            if key(item) == key(value):
                del lst[i]
                return
        elif item == value:
            del lst[i]
            return
    raise ValueError(f'{value!r} not in list')

class TestLargeInputs:
    """Tests with larger inputs to exercise different code paths."""

    def test_contains_with_key_large_list(self):
        """__contains__ with key on large list."""
        skl = SortedKeyList(range(1000), key=lambda x: x % 10)
        assert 5 in skl
        assert 15 in skl
        assert 25 in skl
