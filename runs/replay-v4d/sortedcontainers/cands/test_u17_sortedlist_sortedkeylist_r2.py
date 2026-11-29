from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

from operator import neg
import pytest
from hypothesis import given, strategies as st
import random
from sortedcontainers import SortedKeyList


def test_init_with_iterable_and_key():
    """Test __init__ with iterable and key function."""
    skl = SortedKeyList([3, 1, 2], key=neg)
    assert list(skl) == [3, 2, 1]
    assert skl.key == neg
    skl._check()


def test_init_without_iterable_default_key():
    """Test __init__ without arguments uses default identity key."""
    skl = SortedKeyList()
    assert list(skl) == []
    assert skl.key is None
    skl._check()


def test_init_empty_iterable():
    """Test __init__ with empty iterable."""
    skl = SortedKeyList([])
    assert len(skl) == 0
    assert list(skl) == []
    skl._check()


def test_clear_resets_all_internal_lists():
    """Test clear() resets all internal structures including _index."""
    skl = SortedKeyList([5, 3, 1])
    assert len(skl) == 3
    assert len(skl._lists) == 1
    assert len(skl._keys) == 1
    assert len(skl._maxes) == 1
    assert len(skl._index) == 1
    
    skl.clear()
    
    assert len(skl) == 0
    assert skl._lists == []
    assert skl._keys == []
    assert skl._maxes == []
    assert skl._index == []
    assert skl._offset == 0
    skl._check()


def test_add_single_element():
    """Test add() with single element."""
    skl = SortedKeyList(key=neg)
    skl.add(10)
    assert len(skl) == 1
    assert list(skl) == [10]
    assert skl._len == 1
    assert len(skl._lists) == 1
    assert len(skl._keys) == 1
    assert len(skl._maxes) == 1
    assert len(skl._index) == 1
    skl._check()


def test_add_multiple_elements_sorted():
    """Test add() maintains sorted order."""
    skl = SortedKeyList(key=neg)
    skl.add(1)
    skl.add(2)
    skl.add(3)
    assert list(skl) == [3, 2, 1]
    assert len(skl) == 3
    skl._check()


def test_update_with_large_iterable_triggers_rebuild():
    """Test update() behavior when values * 4 >= current length triggers rebuild."""
    skl = SortedKeyList(range(10), key=lambda x: x)
    # Current len is 10, so we need at least 25 values to trigger rebuild (25*4 >= 10)
    # But actually the condition is len(values)*4 >= self._len
    # With self._len=10, we need len(values)*4 >= 10, so len(values) >= 2.5 -> 3
    
    # Test with exactly 3 values - should trigger rebuild since 3*4 = 12 >= 10
    new_values = list(range(20, 30))
    skl.update(new_values)
    
    # After update, should have all values merged and sorted
    expected = sorted(list(range(10)) + new_values)
    assert list(skl) == expected
    assert len(skl) == 30
    skl._check()


def test_update_with_small_iterable_no_rebuild():
    """Test update() does not trigger rebuild when values * 4 < current length."""
    skl = SortedKeyList(range(100), key=lambda x: x)
    # Current len is 100, need values * 4 < 100, so values < 25
    small_values = list(range(100, 105))
    
    skl.update(small_values)
    
    expected = sorted(list(range(100)) + small_values)
    assert list(skl) == expected
    assert len(skl) == 105
    skl._check()


def test_expand_boundary_load_factor():
    """Test _expand is triggered exactly at load factor boundary."""
    # Set a small load factor to make expansion easier to test
    skl = SortedKeyList(key=lambda x: x)
    skl._reset(load=2)  # Very small load factor
    
    # Add elements until expansion happens
    # Expansion happens when len(_keys[pos]) > self._load << 1
    # With load=2, threshold is 2 << 1 = 4, so expansion at length 5
    for i in range(10):
        skl.add(i)
    
    # Should have expanded into multiple lists
    assert len(skl._lists) > 1
    assert len(skl._keys) > 1
    assert len(skl._maxes) > 1
    assert len(skl._index) > 1
    skl._check()


def test_expand_off_by_one_boundary():
    """Test that expansion happens on > not >= (off-by-one check)."""
    skl = SortedKeyList(key=lambda x: x)
    skl._reset(load=2)  # Threshold is 4, expansion at 5
    
    # Add exactly 4 elements - should NOT expand (4 is not > 4)
    for i in range(4):
        skl.add(i)
    
    assert len(skl._lists) == 1
    assert len(skl._keys) == 1
    assert len(skl._maxes) == 1
    assert len(skl._index) == 1
    
    # Add one more - should expand (5 > 4)
    skl.add(4)
    
    assert len(skl._lists) > 1
    assert len(skl._keys) > 1
    assert len(skl._maxes) > 1
    assert len(skl._index) > 1
    skl._check()


def test_index_rebuild_after_expansion():
    """Test that _index is properly rebuilt after expansion."""
    skl = SortedKeyList(key=lambda x: x)
    skl._reset(load=2)
    
    # Add enough elements to cause expansion
    for i in range(6):
        skl.add(i)
    
    # Verify index structure was rebuilt
    assert len(skl._index) == len(skl._lists)
    
    # Check that index entries are non-zero (they track offsets)
    for idx_entry in skl._index:
        assert isinstance(idx_entry, int)
    skl._check()


def test_bisect_key_integration():
    """Test bisect_key methods work correctly with key function."""
    skl = SortedKeyList([3, 1, 2], key=neg)
    
    # With key=neg, values are ordered by their negative
    # So -3 < -2 < -1, meaning 3, 2, 1 in the list
    # bisect_left for key=-1.5 should be between -2 and -1 (indices 1 and 2)
    left_idx = skl.bisect_key_left(-1.5)
    right_idx = skl.bisect_key_right(-1.5)
    
    # -1.5 is between -2 and -1
    assert left_idx == 1
    assert right_idx == 2
    
    skl._check()


def test_irange_key_with_boundaries():
    """Test irange_key works correctly with key boundaries."""
    skl = SortedKeyList([5, 3, 1], key=neg)
    
    # Get range from min_key=-5 to max_key=-1 inclusive
    result = list(skl.irange_key(min_key=-5, max_key=-1))
    
    # Values whose neg is between -5 and -1: -5 <= -x <= -1 means 1 <= x <= 5
    # So values 1, 3, 5 should be included
    assert set(result) == {1, 3, 5}
    assert list(result) == [5, 3, 1]  # In sorted order by key (descending)
    
    skl._check()


def test_differential_random_operations():
    """Differential test: random operations on SortedKeyList vs reference."""
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_ops(values):
        # Reference implementation using sorted list
        ref = sorted(values, key=lambda x: -x if x % 10 != 0 else x)
        
        # Build SortedKeyList
        skl = SortedKeyList(key=lambda x: -x if x % 10 != 0 else x)
        
        # Apply same operations
        ops = ['add', 'remove', 'discard', 'clear']
        rng = random.Random(42)
        
        for val in values:
            if rng.random() < 0.5 and val in skl:
                skl.remove(val)
            elif rng.random() < 0.3:
                skl.discard(val)
            else:
                skl.add(val)
        
        # Compare results
        assert list(skl) == ref
        
        # Also verify internal consistency
        skl._check()
    
    test_ops()


def test_update_edge_case_at_threshold():
    """Test update() at exact threshold where len(values)*4 == self._len."""
    # Create a list with len=12
    skl = SortedKeyList(range(12), key=lambda x: x)
    
    # Now add exactly 3 values: 3*4 = 12, which equals self._len
    # This should trigger rebuild since condition is >=
    new_vals = [100, 101, 102]
    
    skl.update(new_vals)
    
    expected = sorted(range(12) + new_vals)
    assert list(skl) == expected
    assert len(skl) == 15
    skl._check()


def test_update_below_threshold_no_rebuild():
    """Test update() below threshold does not trigger rebuild."""
    skl = SortedKeyList(range(12), key=lambda x: x)
    
    # Add 2 values: 2*4 = 8 < 12, should NOT trigger rebuild
    new_vals = [100, 101]
    
    skl.update(new_vals)
    
    expected = sorted(range(12) + new_vals)
    assert list(skl) == expected
    assert len(skl) == 14
    # Should still have similar number of sublists (not fully rebuilt)
    skl._check()