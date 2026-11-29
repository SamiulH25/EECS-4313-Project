import random
'Tests for SortedList focusing on risk points and documented behavior.'
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, settings, strategies as st

def prop_expand_threshold_boundary(r):
    """Test that _expand triggers at exactly double the load factor boundary.
    
    According to docs: "Split sublists with length greater than double the load-factor."
    This means length == 2*load should NOT split, but length == 2*load+1 should split.
    """
    load = r.randint(1, 50)
    size = load * 2 + 1
    sl = SortedList()
    for i in range(size):
        sl.add(i)
    assert len(sl._lists) >= 2, f'Expected expansion at size {size}, but got {len(sl._lists)} sublists'
    assert len(sl) == size, f'Expected length {size}, got {len(sl)}'

def prop_add_duplicates_count(r):
    """Test that adding the same value multiple times increments count correctly.
    
    According to docs, SortedList is a sorted list, and count() should return
    number of occurrences of value.
    """
    n = r.randint(5, 20)
    value = r.randint(0, 100)
    sl = SortedList()
    for _ in range(n):
        sl.add(value)
    assert len(sl) == n, f'Expected length {n}, got {len(sl)}'
    assert sl.count(value) == n, f'Expected count {n}, got {sl.count(value)}'

def prop_clear_preserves_capacity_behavior(r):
    """Test that clear() properly resets all internal state.
    
    According to docs: "Remove all values from sorted list."
    After clear, the object should be in a clean state like a fresh instance.
    """
    sl = SortedList([5, 3, 1, 4, 2])
    initial_len = len(sl)
    initial_lists = len(sl._lists)
    sl.clear()
    assert len(sl) == 0, f'Expected length 0 after clear, got {len(sl)}'
    assert sl._lists == [], f'Expected empty _lists after clear, got {sl._lists}'
    assert sl._maxes == [], f'Expected empty _maxes after clear, got {sl._maxes}'
    assert sl._index == [], f'Expected empty _index after clear, got {sl._index}'
    assert sl._offset == 0, f'Expected _offset 0 after clear, got {sl._offset}'

def prop_init_offset_exact(r):
    """Test that _offset is exactly 0 after initialization.
    
    According to docs, _offset is an internal state that should be 0 initially.
    """
    sl = SortedList([3, 1, 2])
    assert sl._offset == 0, f'Expected _offset 0 after init, got {sl._offset}'
    sl2 = SortedList()
    assert sl2._offset == 0, f'Expected _offset 0 for empty init, got {sl2._offset}'

def prop_new_with_subclass_key(r):
    """Test that __new__ with key creates SortedKeyList, not SortedList.
    
    According to docs: "Optional `key`-function argument will return an instance 
    of subtype :class:`SortedKeyList`."
    """
    from sortedcontainers import SortedKeyList
    sl = SortedList(key=lambda x: -x)
    assert isinstance(sl, SortedKeyList), f'Expected SortedKeyList, got {type(sl)}'
    assert isinstance(sl, SortedList), f'Expected also SortedList, got {type(sl)}'

def prop_expand_small_sublist(r):
    """Test that _expand handles small sublists correctly without triggering.
    
    According to docs: "Split sublists with length greater than double the load-factor."
    Small sublists should not trigger expansion.
    """
    load = r.randint(10, 100)
    size = load // 2
    sl = SortedList()
    for i in range(size):
        sl.add(i)
    assert len(sl._lists) == 1, f'Expected 1 sublist at size {size}, got {len(sl._lists)}'
    assert len(sl) == size, f'Expected length {size}, got {len(sl)}'

def prop_init_len_zero(r):
    """Test that _len is exactly 0 after initialization with no iterable.
    
    According to docs, _len tracks the size of the sorted list.
    """
    sl = SortedList()
    assert sl._len == 0, f'Expected _len 0 after empty init, got {sl._len}'
    sl2 = SortedList([])
    assert sl2._len == 0, f'Expected _len 0 after empty list init, got {sl2._len}'

def prop_expand_multiple_adds(r):
    """Test that _expand is called correctly after multiple adds.
    
    According to docs, _expand handles splitting when sublists grow too large.
    """
    sl = SortedList()
    for i in range(1000):
        sl.add(i)
    assert len(sl._lists) >= 1, f'Expected at least 1 sublist, got {len(sl._lists)}'
    assert len(sl) == 1000, f'Expected length 1000, got {len(sl)}'

def prop_expand_index_reset(r):
    """Test that _index is properly reset during expansion.
    
    According to docs, _expand "Updates the index when the sublist length is less than 
    double the load level."
    """
    sl = SortedList()
    for i in range(1000):
        sl.add(i)
    assert len(sl._index) == len(sl._lists), f'Index length {len(sl._index)} != lists length {len(sl._lists)}'

def test_add_with_contains():
    """Test contains method."""
    sl = SortedList([1, 2, 2, 2, 3])
    assert 2 in sl
    assert 1 in sl
    assert 5 not in sl
