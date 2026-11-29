from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList, SortedList


def modulo(val):
    return val % 10


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
def test_irange_default_inclusive(ls):
    """irange with no arguments should yield all elements in order."""
    skl = SortedKeyList(ls)
    result = list(skl.irange())
    expected = list(skl)
    assert result == expected


@given(st.lists(st.integers(-100, 100), min_size=2, max_size=30))
def test_irange_min_only(ls):
    """irange with minimum only should include everything >= minimum."""
    ls_sorted = sorted(ls)
    if not ls_sorted:
        return
    min_val = ls_sorted[0]
    skl = SortedKeyList(ls)
    result = list(skl.irange(minimum=min_val))
    expected = [x for x in ls_sorted if x >= min_val]
    assert result == expected


@given(st.lists(st.integers(-100, 100), min_size=2, max_size=30))
def test_irange_max_only(ls):
    """irange with maximum only should include everything <= maximum."""
    ls_sorted = sorted(ls)
    if not ls_sorted:
        return
    max_val = ls_sorted[-1]
    skl = SortedKeyList(ls)
    result = list(skl.irange(maximum=max_val))
    expected = [x for x in ls_sorted if x <= max_val]
    assert result == expected


@given(st.lists(st.integers(-100, 100), min_size=3, max_size=30))
def test_irange_both_ends(ls):
    """irange with both ends should include all within range."""
    ls_sorted = sorted(ls)
    if len(ls_sorted) < 2:
        return
    min_val = ls_sorted[0]
    max_val = ls_sorted[-1]
    skl = SortedKeyList(ls)
    result = list(skl.irange(minimum=min_val, maximum=max_val))
    expected = [x for x in ls_sorted if min_val <= x <= max_val]
    assert result == expected


@given(st.lists(st.integers(-100, 100), min_size=3, max_size=30))
def test_irange_exclusive_bounds(ls):
    """irange with exclusive bounds should exclude boundary values."""
    ls_sorted = sorted(ls)
    if len(ls_sorted) < 2:
        return
    min_val = ls_sorted[0]
    max_val = ls_sorted[-1]
    skl = SortedKeyList(ls)
    result = list(skl.irange(minimum=min_val, maximum=max_val, inclusive=(False, False)))
    expected = [x for x in ls_sorted if min_val < x < max_val]
    assert result == expected


@given(st.lists(st.integers(-100, 100), min_size=5, max_size=30))
def test_irange_reverse_order(ls):
    """irange with reverse=True should yield values in descending order."""
    ls_sorted = sorted(ls)
    if not ls_sorted:
        return
    min_val = ls_sorted[0]
    max_val = ls_sorted[-1]
    skl = SortedKeyList(ls)
    result = list(skl.irange(minimum=min_val, maximum=max_val, reverse=True))
    expected = reversed([x for x in ls_sorted if min_val <= x <= max_val])
    assert result == expected


@given(st.lists(st.integers(0, 100), min_size=1, max_size=30))
def test_delete_and_rebuild(ls):
    """Deleting elements and rebuilding should maintain sorted order."""
    skl = SortedKeyList(ls, key=modulo)
    original_len = len(skl)
    
    # Delete first half of elements
    to_delete = list(range(original_len // 2))
    for i in to_delete:
        del skl[i]
    
    # Rebuild by adding back
    remaining = [x for x in ls if x not in [ls[i] for i in to_delete]]
    skl.clear()
    skl.update(remaining)
    
    assert list(skl) == sorted(remaining, key=modulo)


def test_delete_boundary_load_factor():
    """Test delete at boundary of load factor threshold."""
    load_factor = SortedList.DEFAULT_LOAD_FACTOR
    threshold = load_factor >> 1
    
    # Create a list where deletion triggers different code paths
    # Test when sublist length is exactly at the threshold
    n = threshold + 1  # Just above threshold
    skl = SortedKeyList(range(n))
    
    # Delete from middle
    mid = n // 2
    del skl[mid]
    
    # Verify structure is still valid
    assert len(skl) == n - 1
    assert list(skl) == list(range(n))[:-1] if n > 1 else []


@given(st.lists(st.integers(0, 100), min_size=1, max_size=20))
def test_delete_maintains_key_order(ls):
    """Delete operations should maintain key-based ordering."""
    key_func = lambda x: (x // 10, x)
    skl = SortedKeyList(ls, key=key_func)
    
    original_keys = [(key_func(x), x) for x in ls]
    original_keys.sort()
    
    # Perform several deletes
    indices_to_delete = list(range(len(ls)))
    random.shuffle(indices_to_delete)
    
    for idx in indices_to_delete[:len(indices_to_delete)//2]:
        val = ls[idx]
        skl.remove(val)
    
    remaining_ls = [x for x in ls if x not in [ls[i] for i in indices_to_delete[:len(indices_to_delete)//2]]]
    remaining_keys = sorted([(key_func(x), x) for x in remaining_ls], key=lambda t: t[0])
    
    result = list(skl)
    expected = [t[1] for t in remaining_keys]
    assert result == expected


def test_delete_single_element_list():
    """Delete the only element from a single-element list."""
    skl = SortedKeyList([42])
    del skl[0]
    assert len(skl) == 0
    assert skl._len == 0
    assert skl._keys == []
    assert skl._lists == []
    assert skl._maxes == []


def test_delete_last_sublist():
    """Delete element from the last sublist."""
    # Create a list that will have multiple sublists after some deletes
    skl = SortedKeyList(range(50))
    
    # Delete elements to force multiple sublists
    del skl[0]
    del skl[-1]
    
    # Now delete from what was the last sublist
    new_len = len(skl)
    if new_len > 0:
        del skl[new_len - 1]
    
    assert len(skl) == new_len - 1
    assert list(skl) == list(range(50))[1:-1]


def test_delete_first_sublist():
    """Delete element from the first sublist."""
    skl = SortedKeyList(range(50))
    
    # Delete from beginning
    del skl[0]
    
    assert len(skl) == 49
    assert list(skl) == list(range(50))[1:]


@given(st.lists(st.integers(0, 100), min_size=2, max_size=30))
def test_delete_with_key_function(ls):
    """Delete operations work correctly with custom key functions."""
    key_func = lambda x: x * -1  # Descending key
    skl = SortedKeyList(ls, key=key_func)
    
    # In key order, this is ascending numerical order
    keys_ordered = sorted([(key_func(x), x) for x in ls], key=lambda t: t[0])
    
    # Delete some elements
    vals_to_delete = [x for x in ls if x % 2 == 0]
    for val in vals_to_delete:
        skl.remove(val)
    
    remaining = [x for x in ls if x % 2 != 0]
    remaining_ordered = sorted([(key_func(x), x) for x in remaining], key=lambda t: t[0])
    
    result = list(skl)
    expected = [t[1] for t in remaining_ordered]
    assert result == expected
