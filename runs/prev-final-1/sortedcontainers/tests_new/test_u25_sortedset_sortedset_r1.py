from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st

def test_count_returns_zero_when_absent():
    """count should return 0 for values not in the set."""
    ss = SortedSet([1, 2, 3])
    assert ss.count(4) == 0

def test_discard_nonexistent():
    """Discarding a non-existent value should not change the set."""
    ss = SortedSet([1, 2, 3])
    ss.discard(4)
    assert len(ss) == 3
    assert 4 not in ss

def test_discard_existing():
    """Discarding an existing value should remove it."""
    ss = SortedSet([1, 2, 3])
    ss.discard(2)
    assert len(ss) == 2
    assert 2 not in ss

def test_count_nonexistent_elements():
    """count should return 0 for all elements not in the set."""
    ss = SortedSet([1, 2, 3])
    for val in range(10):
        if val not in ss:
            assert ss.count(val) == 0

def test_discard_with_key():
    """discard with key function should work correctly."""
    ss = SortedSet([1, 2, 3], key=lambda x: -x)
    ss.discard(2)
    assert 2 not in ss
    assert len(ss) == 2
