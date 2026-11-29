from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList


def test_delete_first_sublist_then_length():
    """Test that deleting from the first sublist correctly reduces length."""
    sl = SortedList([1, 2, 3])
    assert len(sl) == 3
    del sl[0]
    assert len(sl) == 2
    assert list(sl) == [2, 3]


def test_delete_last_sublist_then_length():
    """Test that deleting from the last sublist correctly reduces length."""
    sl = SortedList([1, 2, 3])
    assert len(sl) == 3
    del sl[-1]
    assert len(sl) == 2
    assert list(sl) == [1, 2]


def test_delete_middle_then_check_order():
    """Test that deleting from middle maintains order."""
    sl = SortedList([1, 5, 10, 15, 20])
    del sl[2]
    assert list(sl) == [1, 5, 15, 20]


def test_delete_all_elements():
    """Test that deleting all elements clears the list."""
    sl = SortedList([1, 2, 3])
    del sl[0]
    del sl[0]
    del sl[0]
    assert len(sl) == 0
    assert list(sl) == []


def test_delete_single_element_then_count():
    """Test that count is correct after deletion."""
    sl = SortedList(['a', 'b', 'b', 'c'])
    assert sl.count('b') == 2
    del sl[1]
    assert sl.count('b') == 1
    assert list(sl) == ['a', 'b', 'c']


def test_loc_root_index_zero_returns_idx():
    """Test that loc with pos=0 returns just idx."""
    sl = SortedList([1, 2, 3])
    # Root node (pos=0) should return just the sublist index
    assert sl._loc(0, 0) == 0
    assert sl._loc(0, 1) == 1
    assert sl._loc(0, 2) == 2


def test_loc_boundary_at_load_factor_threshold():
    """Test loc behavior at load factor boundaries."""
    sl = SortedList(range(10))
    # Access various positions to trigger internal indexing
    for i in range(len(sl)):
        result = sl._loc(i // 3, i % 3)
        assert result == i, f"Failed at i={i}"


def test_loc_edge_case_empty_sublist():
    """Test loc when accessing edge of sublist."""
    sl = SortedList([1, 2, 3, 4, 5])
    # Last element of each conceptual sublist
    assert sl._loc(0, 2) == 2
    assert sl._loc(0, 3) == 3
    assert sl._loc(0, 4) == 4


def test_differential_delete_vs_reference():
    """Differential test: compare delete operations against reference implementation."""
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    def test_case(values):
        ref = sorted(values.copy())
        sl = SortedList(values)
        
        # Try to delete random indices multiple times
        ops = []
        while len(sl) > 0 and len(ref) > 0:
            if len(ref) > 0:
                del_ref = ref.pop(0)
                del_sl = sl.pop(0)
                assert del_ref == del_sl, f"Mismatch at start: {del_ref} != {del_sl}"
            elif len(sl) > 0:
                del_ref = ref.pop(-1)
                del_sl = sl.pop(-1)
                assert del_ref == del_sl, f"Mismatch at end: {del_ref} != {del_sl}"
        
        assert len(sl) == len(ref) == 0
    
    test_case()


def test_delete_with_key_function():
    """Test delete works correctly with a key function."""
    items = [(3, 'c'), (1, 'a'), (2, 'b')]
    sl = SortedList(items, key=lambda x: x[0])
    
    original = list(sl)
    del sl[0]  # Remove (1, 'a')
    
    remaining = list(sl)
    assert remaining == [(2, 'b'), (3, 'c')]
    assert sl[0][0] == 2
    assert sl[1][0] == 3


def test_large_list_deletion_performance():
    """Test deletion on a large list doesn't break ordering."""
    n = 1000
    sl = SortedList(range(n))
    
    # Delete from various positions
    for i in range(0, n, 7):
        if i < len(sl):
            del sl[i]
    
    assert len(sl) == n - (n // 7)
    
    # Check that remaining elements are still sorted
    prev = None
    for item in sl:
        if prev is not None:
            assert item >= prev, f"Not sorted: {prev} > {item}"
        prev = item


def test_delete_and_access_consistency():
    """Test that after deletion, access methods remain consistent."""
    sl = SortedList([1, 2, 3, 4, 5])
    del sl[2]
    
    # Check __getitem__
    assert sl[0] == 1
    assert sl[1] == 2
    assert sl[2] == 4
    assert sl[-1] == 5
    assert sl[-2] == 4
    
    # Check iteration
    result = list(sl)
    assert result == [1, 2, 4, 5]
    
    # Check reversed
    rev_result = list(reversed(sl))
    assert rev_result == [5, 4, 2, 1]
    
    # Check len
    assert len(sl) == 4
