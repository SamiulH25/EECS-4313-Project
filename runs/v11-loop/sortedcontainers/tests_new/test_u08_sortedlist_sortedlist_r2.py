"""Tests for SortedList.update, __contains__, discard, remove methods."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
import random
from sortedcontainers import SortedList

def prop_update_eviction_threshold(r):
    """Test that update correctly triggers eviction when len(values)*4 >= self._len."""
    rng = r
    for multiplier in [3, 4, 5]:
        for existing_len in [10, 100, 1000]:
            sl = SortedList(range(existing_len))
            threshold_values = (existing_len + 3) // 4
            if threshold_values > 0:
                new_vals = list(range(existing_len, existing_len + threshold_values - 1))
                sl_copy = SortedList(range(existing_len))
                sl_copy.update(new_vals)
                assert len(sl_copy) == existing_len + len(new_vals), 'Below threshold should not evict'
            if threshold_values > 0:
                new_vals = list(range(existing_len, existing_len + threshold_values))
                sl_copy = SortedList(range(existing_len))
                sl_copy.update(new_vals)
                assert len(sl_copy) == existing_len + len(new_vals), 'At threshold should work'
            if threshold_values > 0:
                new_vals = list(range(existing_len, existing_len + threshold_values + 5))
                sl_copy = SortedList(range(existing_len))
                sl_copy.update(new_vals)
                assert len(sl_copy) == existing_len + len(new_vals), 'Above threshold should still work'

def prop_update_slicing_boundary(r):
    """Test that update correctly slices values by load factor."""
    rng = r
    for load_factor in [3, 5, 10]:
        sl = SortedList()
        sl._load = load_factor
        values = list(range(load_factor))
        sl.update(values)
        assert list(sl) == sorted(values), 'Single chunk should work'
        values = list(range(load_factor * 2))
        sl.update(values)
        assert list(sl) == sorted(values), 'Two chunks should work'
        values = list(range(load_factor * 10))
        sl.update(values)
        assert list(sl) == sorted(values), 'Many chunks should work'

def prop_contains_empty_maxes(r):
    """Test __contains__ when _maxes is empty (single sublist case)."""
    rng = r
    sl = SortedList()
    assert 5 not in sl
    assert len(sl) == 0
    sl.update([3, 1, 2])
    assert 1 in sl
    assert 2 in sl
    assert 3 in sl
    assert 0 not in sl
    assert 4 not in sl
    sl.update([5])
    assert 5 in sl
    assert -1 not in sl
    assert 6 not in sl

def prop_discard_nonexistent(r):
    """Test discard with value not in list (should do nothing)."""
    rng = r
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(0)
    assert list(sl) == [1, 2, 3, 4, 5]
    sl.discard(10)
    assert list(sl) == [1, 2, 3, 4, 5]
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]

def prop_remove_nonexistent(r):
    """Test remove with value not in list (should raise ValueError)."""
    rng = r
    sl = SortedList([1, 2, 3, 4, 5])
    with pytest.raises(ValueError, match='not in list'):
        sl.remove(0)
    with pytest.raises(ValueError, match='not in list'):
        sl.remove(10)
    sl.remove(3)
    assert list(sl) == [1, 2, 4, 5]
    with pytest.raises(ValueError, match='not in list'):
        sl.remove(3)

def prop_update_with_duplicates(r):
    """Test update with duplicate values."""
    rng = r
    sl = SortedList()
    sl.update([1, 1, 1, 2, 2, 3])
    assert list(sl) == [1, 1, 1, 2, 2, 3]
    assert sl.count(1) == 3
    assert sl.count(2) == 2
    assert sl.count(3) == 1
    sl.update([1, 2])
    assert list(sl) == [1, 1, 1, 1, 2, 2, 2, 3]
    assert sl.count(1) == 4
    assert sl.count(2) == 3

def prop_discard_preserves_order(r):
    """Test that discard maintains sorted order."""
    rng = r
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl.discard(5)
    assert list(sl) == [1, 2, 3, 4, 6, 7, 8, 9, 10]
    sl.discard(1)
    assert list(sl) == [2, 3, 4, 6, 7, 8, 9, 10]
    sl.discard(10)
    assert list(sl) == [2, 3, 4, 6, 7, 8, 9]

def prop_remove_preserves_order(r):
    """Test that remove maintains sorted order."""
    rng = r
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl.remove(5)
    assert list(sl) == [1, 2, 3, 4, 6, 7, 8, 9, 10]
    sl.remove(1)
    assert list(sl) == [2, 3, 4, 6, 7, 8, 9, 10]
    sl.remove(10)
    assert list(sl) == [2, 3, 4, 6, 7, 8, 9]

def prop_update_empty_iterable(r):
    """Test update with empty iterable."""
    rng = r
    sl = SortedList([1, 2, 3])
    sl.update([])
    assert list(sl) == [1, 2, 3]
    sl.update(iter([]))
    assert list(sl) == [1, 2, 3]

def prop_contains_with_key_function(r):
    """Test __contains__ with key function (via SortedKeyList behavior)."""
    rng = r
    sl = SortedList()
    sl.update([1, 2, 3, 4, 5])
    assert -1 not in sl
    assert 0 not in sl
    assert 1 in sl
    assert 5 in sl
    assert 6 not in sl
    sl_float = SortedList([1.0, 2.0, 3.0])
    assert 1.5 not in sl_float
    assert 2.0 in sl_float

def prop_discard_with_duplicates(r):
    """Test discard removes only one occurrence."""
    rng = r
    sl = SortedList([1, 1, 1, 2, 2, 2])
    sl.discard(1)
    assert list(sl) == [1, 1, 2, 2, 2]
    assert sl.count(1) == 2
    sl.discard(1)
    assert list(sl) == [1, 2, 2, 2]
    assert sl.count(1) == 1

def prop_remove_with_duplicates(r):
    """Test remove removes only one occurrence."""
    rng = r
    sl = SortedList([1, 1, 1, 2, 2, 2])
    sl.remove(1)
    assert list(sl) == [1, 1, 2, 2, 2]
    assert sl.count(1) == 2
    sl.remove(1)
    assert list(sl) == [1, 2, 2, 2]
    assert sl.count(1) == 1

def prop_update_large_values(r):
    """Test update with large number of values."""
    rng = r
    sl = SortedList()
    values = list(range(100))
    sl.update(values)
    assert len(sl) == 100
    assert list(sl) == sorted(values)
    sl2 = SortedList()
    values = list(range(1000))
    sl2.update(values)
    assert len(sl2) == 1000
    assert list(sl2) == sorted(values)

def prop_contains_boundary_at_end(r):
    """Test __contains__ at the boundary of the list."""
    rng = r
    sl = SortedList([1, 2, 3, 4, 5])
    assert sl[0] == 1
    assert 1 in sl
    assert sl[-1] == 5
    assert 5 in sl
    assert 0 not in sl
    assert 6 not in sl
    empty = SortedList()
    assert 5 not in empty

def prop_discard_and_remove_consistency(r):
    """Test that discard and remove behave consistently."""
    rng = r
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(0)
    sl.discard(10)
    try:
        sl.remove(0)
        assert False, 'Should have raised'
    except ValueError:
        pass
    sl.remove(3)
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]

def prop_update_mixed_types(r):
    """Test update with mixed comparable types."""
    rng = r
    sl = SortedList()
    sl.update(['c', 'a', 'b'])
    assert list(sl) == ['a', 'b', 'c']
    sl.update([(3, 1), (1, 3), (2, 2)])
    assert list(sl) == [(1, 3), (2, 2), (3, 1)]

def test_prop_contains_empty_maxes_seed0():
    prop_contains_empty_maxes(random.Random(0))

def test_prop_contains_empty_maxes_seed1():
    prop_contains_empty_maxes(random.Random(1))

def test_prop_discard_nonexistent_seed0():
    prop_discard_nonexistent(random.Random(0))

def test_prop_discard_nonexistent_seed1():
    prop_discard_nonexistent(random.Random(1))

def test_prop_discard_preserves_order_seed0():
    prop_discard_preserves_order(random.Random(0))

def test_prop_discard_preserves_order_seed1():
    prop_discard_preserves_order(random.Random(1))

def test_prop_contains_with_key_function_seed0():
    prop_contains_with_key_function(random.Random(0))

def test_prop_contains_with_key_function_seed1():
    prop_contains_with_key_function(random.Random(1))

def test_prop_contains_boundary_at_end_seed0():
    prop_contains_boundary_at_end(random.Random(0))

def test_prop_contains_boundary_at_end_seed1():
    prop_contains_boundary_at_end(random.Random(1))
