"""
Tests for SortedKeyList.__contains__, discard, remove methods.
Focus on the risk points where bugs are injected.
"""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
import random
from sortedcontainers import SortedKeyList

def modulo(val):
    """Key function that maps values to 0-9."""
    return val % 10

def prop_contains_agrees_with_reference(r):
    """SortedKeyList.__contains__ should agree with checking membership in a reference list."""
    rng = r
    n = rng.choice(range(1, 11))
    key_func = rng.choice([lambda x: x, lambda x: x % 5, lambda x: x % 10])
    values = [rng.choice(range(100)) for _ in range(n)]
    skl = SortedKeyList(values, key=key_func)
    ref_list = list(values)
    for test_val in values + [rng.choice(range(100)) for _ in range(5)]:
        expected = test_val in ref_list
        actual = test_val in skl
        assert actual == expected, f'Contains mismatch: {test_val}, expected {expected}, got {actual}, skl={list(skl)}'

def prop_discard_does_not_skip_elements(r):
    """discard should check all elements with the same key, not skip any."""
    rng = r
    base_key = rng.choice(range(10))
    n = rng.choice(range(1, 8))
    values = [base_key + i for i in range(n)]
    skl = SortedKeyList(values, key=modulo)
    for discard_val in values:
        skl_copy = SortedKeyList(values, key=modulo)
        skl_copy.discard(discard_val)
        assert discard_val not in skl_copy
        assert len(skl_copy) == n - 1
        assert discard_val in list(values) - [discard_val]

def prop_remove_raises_when_not_found(r):
    """remove should raise ValueError when value is not in the list."""
    rng = r
    n = rng.choice(range(1, 11))
    key_func = rng.choice([lambda x: x, lambda x: x % 5])
    values = [rng.choice(range(100)) for _ in range(n)]
    skl = SortedKeyList(values, key=key_func)
    for test_val in [rng.choice(range(100)) for _ in range(5)]:
        if test_val not in skl:
            with pytest.raises(ValueError):
                skl.remove(test_val)

def prop_contains_with_multiple_sublists(r):
    """__contains__ should work correctly when elements span multiple sublists."""
    rng = r
    n = rng.choice(range(5, 20))
    key_func = lambda x: x % 3
    values = [i for i in range(n)]
    skl = SortedKeyList(values, key=key_func)
    for val in values:
        expected = val in values
        actual = val in skl
        assert actual == expected, f'Contains failed for {val}: expected {expected}, got {actual}'

def prop_discard_handles_duplicates(r):
    """discard with key function should handle duplicate keys correctly."""
    rng = r
    n = rng.choice(range(2, 10))
    base = rng.choice(range(10))
    values = [base + i for i in range(n)]
    skl = SortedKeyList(values, key=modulo)
    for val in values[:3]:
        skl_copy = SortedKeyList(values, key=modulo)
        skl_copy.discard(val)
        assert val not in skl_copy
        assert len(skl_copy) == n - 1

def prop_remove_with_key_function(r):
    """remove with key function should find exact value."""
    rng = r
    n = rng.choice(range(2, 10))
    key_func = lambda x: x % 5
    values = [rng.choice(range(50)) for _ in range(n)]
    skl = SortedKeyList(values, key=key_func)
    for val in values[:3]:
        if val in skl:
            skl_copy = SortedKeyList(values, key=key_func)
            skl_copy.remove(val)
            assert val not in skl_copy
            assert len(skl_copy) == n - 1

def prop_contains_boundary_empty(r):
    """__contains__ with empty list should return False."""
    rng = r
    skl = SortedKeyList(key=lambda x: x)
    assert 0 not in skl
    assert -1 not in skl
    assert 'anything' not in skl

def prop_discard_noop_when_not_found(r):
    """discard should be a no-op when value not found."""
    rng = r
    values = [rng.choice(range(100)) for _ in range(5)]
    skl = SortedKeyList(values, key=lambda x: x % 5)
    for test_val in [rng.choice(range(100)) for _ in range(5)]:
        if test_val not in skl:
            skl.discard(test_val)
            assert len(skl) == len(values)
            assert list(skl) == values

def prop_remove_exact_match_with_duplicates(r):
    """remove should remove exactly one occurrence of the value."""
    rng = r
    n = rng.choice(range(3, 10))
    base = rng.choice(range(10))
    values = [base + i for i in range(n)]
    skl = SortedKeyList(values, key=lambda x: x)
    for val in values[:3]:
        skl_copy = SortedKeyList(values, key=lambda x: x)
        skl_copy.remove(val)
        assert val not in skl_copy
        assert len(skl_copy) == n - 1
        for v in values:
            if v != val:
                assert v in skl_copy

def prop_discard_with_key_and_duplicates(r):
    """discard with key function should handle duplicates correctly."""
    rng = r
    n = rng.choice(range(3, 10))
    base = rng.choice(range(10))
    values = [base + i for i in range(n)]
    skl = SortedKeyList(values, key=modulo)
    for val in values[:3]:
        skl_copy = SortedKeyList(values, key=modulo)
        if val in skl_copy:
            skl_copy.discard(val)
            assert val not in skl_copy
            assert len(skl_copy) == n - 1

def prop_contains_key_function_edge(r):
    """__contains__ with key function should handle edge cases."""
    rng = r
    n = rng.choice(range(1, 15))
    key_func = lambda x: x % 2
    values = [rng.choice(range(100)) for _ in range(n)]
    skl = SortedKeyList(values, key=key_func)
    for val in values:
        expected = val in values
        actual = val in skl
        assert actual == expected

def prop_discard_key_function_with_negatives(r):
    """discard with key function should work with negative numbers."""
    rng = r
    values = [-5, -3, -1, 0, 1, 3, 5]
    skl = SortedKeyList(values, key=abs)
    for val in values:
        skl_copy = SortedKeyList(values, key=abs)
        skl_copy.discard(val)
        assert val not in skl_copy
        assert len(skl_copy) == len(values) - 1

def prop_remove_key_function_with_negatives(r):
    """remove with key function should work with negative numbers."""
    rng = r
    values = [-5, -3, -1, 0, 1, 3, 5]
    skl = SortedKeyList(values, key=abs)
    for val in values:
        if val in skl:
            skl_copy = SortedKeyList(values, key=abs)
            skl_copy.remove(val)
            assert val not in skl_copy
            assert len(skl_copy) == len(values) - 1

def prop_contains_large_dataset(r):
    """__contains__ should work correctly on larger datasets."""
    rng = r
    n = rng.choice(range(10, 50))
    values = list(range(n))
    skl = SortedKeyList(values, key=lambda x: x % 7)
    for val in values:
        expected = val in values
        actual = val in skl
        assert actual == expected

def prop_discard_all_elements(r):
    """discard should be able to remove all elements one by one."""
    rng = r
    values = [rng.choice(range(100)) for _ in range(rng.choice(range(1, 8)))]
    skl = SortedKeyList(values, key=lambda x: x % 3)
    while len(skl) > 0:
        if skl:
            any_val = list(skl)[0]
            skl.discard(any_val)
    assert len(skl) == 0

def prop_remove_all_elements(r):
    """remove should be able to remove all elements one by one."""
    rng = r
    values = [rng.choice(range(100)) for _ in range(rng.choice(range(1, 8)))]
    skl = SortedKeyList(values, key=lambda x: x % 3)
    while len(skl) > 0:
        if skl:
            any_val = list(skl)[0]
            skl.remove(any_val)
    assert len(skl) == 0

def test_prop_contains_agrees_with_reference_seed0():
    prop_contains_agrees_with_reference(random.Random(0))

def test_prop_contains_agrees_with_reference_seed3():
    prop_contains_agrees_with_reference(random.Random(3))

def test_prop_contains_with_multiple_sublists_seed0():
    prop_contains_with_multiple_sublists(random.Random(0))

def test_prop_contains_with_multiple_sublists_seed1():
    prop_contains_with_multiple_sublists(random.Random(1))

def test_prop_contains_key_function_edge_seed0():
    prop_contains_key_function_edge(random.Random(0))

def test_prop_contains_key_function_edge_seed1():
    prop_contains_key_function_edge(random.Random(1))

def test_prop_discard_key_function_with_negatives_seed0():
    prop_discard_key_function_with_negatives(random.Random(0))

def test_prop_discard_key_function_with_negatives_seed1():
    prop_discard_key_function_with_negatives(random.Random(1))

def test_prop_contains_large_dataset_seed0():
    prop_contains_large_dataset(random.Random(0))

def test_prop_contains_large_dataset_seed1():
    prop_contains_large_dataset(random.Random(1))
