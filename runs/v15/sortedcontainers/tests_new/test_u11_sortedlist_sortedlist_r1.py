"""Tests for SortedList __delitem__ and __getitem__ boundary conditions."""
from sortedcontainers import *
import random
from sortedcontainers import SortedList
from hypothesis import given, strategies as st
import pytest

def prop_delitem_preserves_sorting(r):
    """Deleting items preserves sorted order."""
    sl = SortedList(range(100))
    for _ in range(20):
        if sl:
            idx = r.randint(-len(sl), len(sl) - 1)
            del sl[idx]
    lst = list(sl)
    assert lst == sorted(lst), f'List not sorted after deletions: {lst}'

def prop_delitem_slice_preserves_sorting(r):
    """Deleting slices preserves sorted order."""
    sl = SortedList(range(200))
    for _ in range(10):
        start = r.randint(0, min(50, len(sl) - 1))
        stop = r.randint(start + 1, min(150, len(sl)))
        del sl[start:stop]
    lst = list(sl)
    assert lst == sorted(lst), f'List not sorted after slice deletion: {lst}'

def prop_getitem_slice_matches_reference(r):
    """Slice getitem matches Python list behavior."""
    sl = SortedList(range(50))
    start = r.randint(0, len(sl) - 1)
    stop = r.randint(start + 1, len(sl) + 1)
    step = r.choice([1, -1])
    result = sl[start:stop:step]
    ref = list(range(50))
    ref_result = ref[start:stop:step]
    assert result == ref_result, f'Mismatch at slice [{start}:{stop}:{step}]: {result} != {ref_result}'

def prop_delitem_count_matches(r):
    """Deleting items reduces length correctly."""
    sl = SortedList(range(50))
    for _ in range(10):
        idx = r.randint(0, len(sl) - 1)
        del sl[idx]
    assert len(sl) == 50 - 10, f'Length mismatch after {10} deletions: {len(sl)}'

def prop_getitem_negative_index_matches(r):
    """Negative indexing works correctly."""
    sl = SortedList(range(100))
    for idx in [-1, -2, -5, -10, -len(sl)]:
        if sl:
            val = sl[idx]
            ref = list(sl)
            assert val == ref[idx], f'Negative index {idx}: {val} != {ref[idx]}'

def prop_delitem_reversed_step(r):
    """Deleting with reversed step deletes correct items."""
    sl = SortedList(range(20))
    indices = list(range(len(sl) - 1, -1, -2))
    for idx in indices:
        if idx < len(sl):
            del sl[idx]
    lst = list(sl)
    assert lst == sorted(lst), f'List not sorted after reversed step deletion: {lst}'

def prop_getitem_boundary_start_stop(r):
    """Boundary values for start and stop in slicing."""
    sl = SortedList(range(100))
    result = sl[len(sl):]
    assert result == [], f'Empty slice from end: {result}'
    result = sl[0:len(sl)]
    assert result == list(sl), f'Full slice: {result} != {list(sl)}'
    result = sl[0:len(sl)]
    assert result == list(sl), f'Full slice from 0: {result} != {list(sl)}'

def prop_getitem_step_minus_one(r):
    """Negative step slicing works correctly."""
    sl = SortedList(range(50))
    for start in [0, 10, 20, 40]:
        for stop in [10, 20, 30, 40, 45, 50]:
            if start > stop:
                result = sl[start:stop:-1]
                ref = list(range(50))[start:stop:-1]
                assert result == ref, f'Mismatch at [{start}:{stop:-1}]: {result} != {ref}'

def prop_delitem_slice_step(r):
    """Deleting with step preserves sorted order of remaining items."""
    sl = SortedList(range(50))
    for idx in range(1, len(sl), 2):
        del sl[idx]
    lst = list(sl)
    assert lst == sorted(lst), f'List not sorted after step deletion: {lst}'

def prop_getitem_single_element(r):
    """Single element access works correctly."""
    sl = SortedList([5])
    assert sl[0] == 5
    assert sl[-1] == 5
    assert len(sl) == 1

def prop_getitem_empty_list(r):
    """Empty list raises IndexError."""
    sl = SortedList()
    with pytest.raises(IndexError):
        sl[0]
    with pytest.raises(IndexError):
        sl[-1]
    with pytest.raises(IndexError):
        sl[0:1]

def prop_delitem_empty_slice(r):
    """Deleting empty slice doesn't change list."""
    sl = SortedList(range(10))
    original_len = len(sl)
    del sl[5:5]
    assert len(sl) == original_len
    assert list(sl) == list(range(10))

def prop_getitem_full_list_slice(r):
    """Full list slice returns all items."""
    sl = SortedList(range(100))
    result = sl[0:len(sl)]
    assert len(result) == 100
    assert result == list(range(100))

def prop_delitem_multiple_items(r):
    """Deleting multiple items at once works correctly."""
    sl = SortedList(range(50))
    start = r.randint(10, 20)
    stop = r.randint(start + 5, 35)
    del sl[start:stop]
    assert len(sl) == 50 - (stop - start)
    lst = list(sl)
    assert lst == sorted(lst)
    assert sl[start - 1] == start - 1 if start > 0 else True
    assert sl[stop] == stop if stop < len(sl) else True

def prop_getitem_cross_list_slice(r):
    """Slicing across multiple internal lists works correctly."""
    sl = SortedList(range(1000))
    for i in range(100):
        sl.add(i * 1000 + i)
    start = r.randint(0, 500)
    stop = r.randint(start + 100, 1000)
    result = sl[start:stop]
    ref = list(range(1000))[start:stop]
    assert result == ref, f'Cross-list slice mismatch: {result} != {ref}'

def test_prop_delitem_slice_preserves_sorting_seed2():
    prop_delitem_slice_preserves_sorting(random.Random(2))
