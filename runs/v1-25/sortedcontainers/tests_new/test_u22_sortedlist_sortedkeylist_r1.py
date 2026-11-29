import pytest
from sortedcontainers import SortedKeyList, SortedList
from hypothesis import given, strategies as st
import random

def modulo(val):
    return val % 10

def test_add_basic():
    """Test basic addition of two SortedKeyLists."""
    skl1 = SortedKeyList([5, 4, 3], key=modulo)
    skl2 = SortedKeyList([2, 1, 0], key=modulo)
    result = skl1 + skl2
    assert list(result) == [5, 4, 3, 2, 1, 0]
    assert result.key == modulo

def test_add_with_other_iterable():
    """Test addition with a regular list."""
    skl = SortedKeyList([5, 4, 3], key=modulo)
    other = [2, 1, 0]
    result = skl + other
    assert list(result) == [5, 4, 3, 2, 1, 0]

def test_mul_basic():
    """Test basic multiplication of SortedKeyList."""
    skl = SortedKeyList([3, 2, 1], key=modulo)
    result = skl * 2
    assert list(result) == [3, 3, 2, 2, 1, 1]
