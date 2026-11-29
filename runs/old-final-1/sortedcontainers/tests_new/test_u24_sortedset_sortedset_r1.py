from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
from hypothesis import given, strategies as st
import random

def negate(value):
    return -value

def test_contains_basic():
    """Test __contains__ with basic values."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert 3 in ss
    assert 1 in ss
    assert 5 in ss
    assert 10 not in ss
    assert 0 not in ss

def test_contains_empty():
    """Test __contains__ with empty sorted set."""
    ss = SortedSet()
    assert 1 not in ss
    assert 0 not in ss
    assert -1 not in ss

def test_contains_with_key():
    """Test __contains__ with key function."""
    ss = SortedSet([1, 2, 3, 4, 5], key=lambda x: x * 2)
    assert 2 in ss
    assert 4 in ss
    assert 6 not in ss
    assert 10 not in ss

def test_contains_differential():
    """Differential test for __contains__."""
    values = [random.randint(-100, 100) for _ in range(100)]
    ss = SortedSet(values)
    for val in values:
        assert (val in ss) == (val in list(ss))

def test_init_iterable_then_contains():
    """Test that __init__ with iterable and __contains__ work together."""
    values = [3, 1, 2, 5, 4]
    ss = SortedSet(values)
    for v in values:
        assert v in ss
    assert 0 not in ss
    assert 6 not in ss

def test_init_key_then_contains():
    """Test that __init__ with key and __contains__ work together."""
    ss = SortedSet([3, 1, 2, 5, 4], key=negate)
    for v in [3, 1, 2, 5, 4]:
        assert v in ss
    assert 0 not in ss
