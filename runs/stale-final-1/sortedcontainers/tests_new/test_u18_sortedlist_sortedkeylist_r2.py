"""Tests for SortedKeyList __contains__, discard, remove - exposing bugs at risk points."""
from sortedcontainers import *
import random
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def prop_contains_multisublist(r):
    """__contains__ should work correctly across multiple sublists with key function."""
    skl = SortedKeyList()
    values = list(range(50))
    key = lambda x: x % 10
    for v in values:
        skl.add(v)
    for v in values:
        expected = v in values
        assert v in skl == expected, f'contains failed for {v}: expected {expected}, got {v in skl}'
    skl2 = SortedKeyList([1, 1, 2, 2, 3, 3], key=lambda x: x)
    assert 1 in skl2
    assert 2 in skl2
    assert 3 in skl2
    assert 4 not in skl2

def prop_discard_multisublist(r):
    """discard should work correctly across multiple sublists with key function."""
    skl = SortedKeyList()
    values = list(range(50))
    key = lambda x: x % 10
    for v in values:
        skl.add(v)
    for v in values:
        if v in skl:
            skl.discard(v)
    for v in values:
        assert v not in skl, f'discard failed for {v}: still in list'

def prop_discard_noop_with_key(r):
    """discard should be a no-op when value not found (especially with key function)."""
    skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: -x)
    original_len = len(skl)
    skl.discard(0)
    assert len(skl) == original_len, 'discard changed length when value not found'
    skl.discard(100)
    assert len(skl) == original_len, 'discard changed length when value not found'
    skl2 = SortedKeyList([1, 2, 3], key=lambda x: x * 2)
    original_len2 = len(skl2)
    skl2.discard(5)
    assert len(skl2) == original_len2, 'discard changed length when value not found with key'

def prop_remove_multisublist(r):
    """remove should work correctly across multiple sublists with key function."""
    skl = SortedKeyList()
    values = list(range(50))
    key = lambda x: x % 10
    for v in values:
        skl.add(v)
    for v in values:
        if v in skl:
            skl.remove(v)
    for v in values:
        assert v not in skl, f'remove failed for {v}: still in list'

def prop_remove_raises_with_key(r):
    """remove should raise ValueError when value not found (especially with key function)."""
    skl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: -x)
    try:
        skl.remove(0)
        assert False, 'remove should have raised ValueError'
    except ValueError:
        pass
    try:
        skl.remove(100)
        assert False, 'remove should have raised ValueError'
    except ValueError:
        pass

def prop_contains_empty_with_key(r):
    """__contains__ should return False for empty list (edge case)."""
    skl = SortedKeyList(key=lambda x: x)
    assert 1 not in skl
    assert 0 not in skl
    assert -1 not in skl
    skl2 = SortedKeyList(key=lambda x: -x)
    assert 1 not in skl2
    assert 0 not in skl2

def prop_discard_empty_with_key(r):
    """discard on empty list should be a no-op."""
    skl = SortedKeyList(key=lambda x: x)
    original_len = len(skl)
    skl.discard(1)
    assert len(skl) == original_len
    skl2 = SortedKeyList(key=lambda x: -x)
    original_len2 = len(skl2)
    skl2.discard(1)
    assert len(skl2) == original_len2

def prop_remove_empty_with_key(r):
    """remove on empty list should raise ValueError."""
    skl = SortedKeyList(key=lambda x: x)
    try:
        skl.remove(1)
        assert False, 'remove should have raised ValueError'
    except ValueError:
        pass
    skl2 = SortedKeyList(key=lambda x: -x)
    try:
        skl2.remove(1)
        assert False, 'remove should have raised ValueError'
    except ValueError:
        pass

def prop_contains_boundary_at_end(r):
    """__contains__ should work at boundary (last element)."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    assert 5 in skl
    assert 4 in skl
    assert 3 in skl
    assert 2 in skl
    assert 1 in skl
    assert 6 not in skl

def prop_discard_boundary_at_end(r):
    """discard should work at boundary (last element)."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl.discard(5)
    assert 5 not in skl
    assert len(skl) == 4
    skl.discard(1)
    assert 1 not in skl
    assert len(skl) == 3

def prop_remove_boundary_at_end(r):
    """remove should work at boundary (last element)."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl.remove(5)
    assert 5 not in skl
    assert len(skl) == 4
    skl.remove(1)
    assert 1 not in skl
    assert len(skl) == 3

def test_contains_with_duplicates():
    """__contains__ should work with duplicate values (same key)."""
    skl = SortedKeyList([1, 1, 1, 2, 2, 3], key=lambda x: x)
    assert 1 in skl
    assert 2 in skl
    assert 3 in skl
    assert 4 not in skl
    skl2 = SortedKeyList([1, 2, 1, 3, 2], key=lambda x: x % 2)
    assert 1 in skl2
    assert 2 in skl2
    assert 3 in skl2

def test_contains_with_large_dataset():
    """__contains__ should work with large dataset."""
    skl = SortedKeyList(range(1000))
    for i in range(1000):
        assert i in skl, f'contains failed for {i}'
    skl2 = SortedKeyList(range(1000), key=lambda x: x % 100)
    for i in range(1000):
        assert i in skl2, f'contains failed for {i} with key'
    skl3 = SortedKeyList(range(1000), key=lambda x: -x)
    for i in range(1000):
        assert i in skl3, f'contains failed for {i} with neg key'
