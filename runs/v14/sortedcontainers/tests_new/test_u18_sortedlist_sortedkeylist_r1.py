"""Tests for SortedKeyList.__contains__, discard, remove with key functions."""
from sortedcontainers import *
from sortedcontainers import SortedKeyList
import pytest
from hypothesis import given, strategies as st

def identity(x):
    return x

def modulo(x):
    return x % 10

def test_contains_multiple_sublists():
    """Contains should work across multiple sublists with key function."""
    skl = SortedKeyList(range(20), key=modulo)
    assert 5 in skl
    assert 15 in skl
    assert 25 not in skl

def test_contains_at_boundary():
    """Contains should work at the boundary of sublists."""
    skl = SortedKeyList(range(100), key=modulo)
    for val in range(100):
        assert val in skl

def test_contains_index_boundary():
    """Contains should correctly handle index boundaries in sublists."""
    skl = SortedKeyList(range(50), key=lambda x: x % 10)
    for i in range(50):
        assert i in skl, f'Value {i} should be in list'

def test_contains_agrees_with_reference():
    """__contains__ should agree with reference implementation."""
    import random
    random.seed(42)
    for _ in range(100):
        n = random.randint(0, 50)
        values = [random.randint(0, 100) for _ in range(n)]
        key_fn = lambda x: x % 10
        skl = SortedKeyList(values, key=key_fn)
        for val in values:
            assert val in skl, f'Value {val} should be in list'
        for val in range(200):
            if val not in values:
                assert val not in skl, f'Value {val} should not be in list'

def test_contains_with_large_list():
    """Contains should work with large list spanning many sublists."""
    skl = SortedKeyList(range(10000), key=lambda x: x % 100)
    for i in range(0, 10000, 100):
        assert i in skl
        assert i + 1 in skl
