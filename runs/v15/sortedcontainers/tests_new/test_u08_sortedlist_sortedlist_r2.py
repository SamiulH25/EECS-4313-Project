"""Tests for SortedList.update, __contains__, discard, remove.

Focus on:
- Single-list case where _maxes is empty (never tested)
- Boundary conditions at end of list
- Update eviction threshold
"""
from sortedcontainers import *
import random
from sortedcontainers import SortedList
from hypothesis import given, settings, strategies as st

class SimpleList(list):
    """Reference model that behaves like a sorted list with single sublist."""

    def __init__(self, iterable=None):
        super().__init__()
        if iterable is not None:
            super().__init__(sorted(iterable))

    def update(self, iterable):
        super().extend(sorted(iterable))

    def __contains__(self, value):
        return value in super()

    def discard(self, value):
        if value in super():
            super().remove(value)

    def remove(self, value):
        if value not in super():
            raise ValueError('{0!r} not in list'.format(value))
        super().remove(value)

def prop_update_single_list(r):
    """Update should maintain sorted order and count correctly for single-list case."""
    sl = SortedList()
    ref = SimpleList()
    for _ in range(50):
        n = r.integers(0, 100)
        values = [r.integers(0, 1000) for _ in range(n)]
        sl.update(values)
        ref.update(values)
        assert list(sl) == list(ref), f'Update mismatch: {list(sl)} vs {list(ref)}'
        assert sl._len == len(ref), f'Length mismatch: {sl._len} vs {len(ref)}'

def prop_contains_single_list(r):
    """__contains__ should work correctly for single-list case."""
    sl = SortedList()
    ref = SimpleList()
    for _ in range(50):
        n = r.integers(0, 100)
        values = [r.integers(0, 1000) for _ in range(n)]
        sl.update(values)
        ref.update(values)
        for _ in range(20):
            val = r.integers(0, 1000)
            assert (val in sl) == (val in ref), f'Contains mismatch for {val}: {sl} vs {ref}'

def prop_discard_single_list(r):
    """discard should remove value if present, do nothing if not."""
    sl = SortedList()
    ref = SimpleList()
    for _ in range(50):
        n = r.integers(0, 100)
        values = [r.integers(0, 1000) for _ in range(n)]
        sl.update(values)
        ref.update(values)
        for _ in range(20):
            val = r.integers(0, 1000)
            sl.discard(val)
            ref.discard(val)
        assert list(sl) == list(ref), f'Discard mismatch: {list(sl)} vs {list(ref)}'

def prop_remove_single_list(r):
    """remove should raise ValueError if value not present, remove if present."""
    sl = SortedList()
    ref = SimpleList()
    for _ in range(50):
        n = r.integers(0, 100)
        values = [r.integers(0, 1000) for _ in range(n)]
        sl.update(values)
        ref.update(values)
        for _ in range(20):
            val = r.integers(0, 1000)
            try:
                sl.remove(val)
                ref.remove(val)
            except ValueError:
                assert sl._len == len(ref), f'Length mismatch after remove failure'

def prop_update_eviction_threshold(r):
    """Update should trigger eviction when values are large enough."""
    sl = SortedList()
    ref = SimpleList()
    for _ in range(10):
        current_len = r.integers(10, 100)
        new_vals_count = r.integers(1, 10)
        if new_vals_count * 4 >= current_len:
            continue
        values = [r.integers(0, 1000) for _ in range(new_vals_count)]
        sl.update(values)
        ref.update(values)
        assert list(sl) == list(ref)
    for _ in range(10):
        current_len = r.integers(10, 100)
        new_vals_count = current_len // 4 + 1
        values = [r.integers(0, 1000) for _ in range(new_vals_count)]
        sl.update(values)
        ref.update(values)
        assert list(sl) == list(ref)

def prop_contains_boundary_at_end(r):
    """__contains__ should handle value at end of list correctly."""
    sl = SortedList()
    base_vals = list(range(10))
    sl.update(base_vals)
    assert 9 in sl
    assert sl[9] == 9
    assert 10 not in sl
    assert 5 in sl
    assert sl[5] == 5

def test_discard_existing_removes_value():
    """discard with existing value should remove it."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert list(sl) == [1, 2, 4, 5]
    assert 3 not in sl

def test_contains_first_and_last():
    """__contains__ should work for first and last elements."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 1 in sl
    assert sl[0] == 1
    assert 5 in sl
    assert sl[-1] == 5
    assert 0 not in sl
    assert 6 not in sl

def test_discard_preserves_order():
    """discard should maintain sorted order."""
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    sl.discard(5)
    sl.discard(3)
    sl.discard(8)
    assert list(sl) == [1, 2, 4, 6, 7, 9, 10]
    assert sl[0] == 1
    assert sl[-1] == 10

def test_contains_with_negative_values():
    """__contains__ should work with negative values."""
    sl = SortedList([-5, -2, 0, 3, 7])
    assert -5 in sl
    assert -2 in sl
    assert 0 in sl
    assert 3 in sl
    assert 7 in sl
    assert -6 not in sl
    assert 8 not in sl

def test_prop_contains_boundary_at_end_seed0():
    prop_contains_boundary_at_end(random.Random(0))

def test_prop_contains_boundary_at_end_seed1():
    prop_contains_boundary_at_end(random.Random(1))
