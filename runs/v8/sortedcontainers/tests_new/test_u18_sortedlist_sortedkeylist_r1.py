"""Tests for SortedKeyList __contains__, discard, remove with focus on boundary conditions."""
from sortedcontainers import *
from sortedcontainers import SortedKeyList
import pytest
from hypothesis import given, settings
from hypothesis.strategies import integers, lists

def test_contains_multiple_elements_same_key():
    """Test __contains__ with multiple elements having same key."""

    def key_func(x):
        return x % 3
    skl = SortedKeyList([1, 2, 4, 5, 7], key=key_func)
    assert 1 in skl
    assert 4 in skl
    assert 7 in skl
    assert 2 in skl
    assert 5 in skl

def test_remove_multiple_elements_same_key():
    """Test remove works correctly with multiple elements having same key."""

    def key_func(x):
        return x % 3
    skl = SortedKeyList([1, 2, 4, 5, 7], key=key_func)
    skl.remove(4)
    assert 4 not in skl
    assert 1 in skl
    assert 7 in skl
