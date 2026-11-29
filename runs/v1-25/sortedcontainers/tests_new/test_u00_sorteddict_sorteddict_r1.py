"""Tests for SortedDict focusing on __init__, key, iloc, clear, __delitem__, __iter__, __reversed__."""
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict

def test_init_key_function():
    """Test init with a key function argument."""

    def negate(k):
        return -k
    d = SortedDict(negate, [('a', 1), ('b', 2), ('c', 3)])
    assert list(d.keys()) == ['c', 'b', 'a']
    assert d.key == negate

def test_init_key_then_iterable():
    """Test that key function comes before other args."""

    def negate(k):
        return -k
    d = SortedDict(negate, [('a', 1), ('b', 2)])
    assert list(d.keys()) == ['b', 'a']

def test_delitem_middle_element():
    """Test deleting middle element maintains sorted order."""
    d = SortedDict(list(range(10)))
    del d[5]
    keys = list(d.keys())
    assert keys[4] == 4
    assert keys[5] == 6
    assert keys == list(range(10))[:5] + list(range(10))[6:]
