"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
import bisect
from sortedcontainers import SortedList

def test_bisect_left_empty_list():
    """bisect_left on empty list should return 0, not 1."""
    sl = SortedList()
    assert sl.bisect_left(42) == 0

def _make_reference_sortedlist(iterable):
    """Create a reference sorted list implementation."""
    data = sorted(iterable)
    return data

def test_differential_bisect_left_random():
    """bisect_left should match reference implementation for random inputs."""
    import random
    random.seed(42)
    for _ in range(100):
        data = [random.randint(0, 100) for _ in range(random.randint(0, 30))]
        sl = SortedList(data)
        ref = _make_reference_sortedlist(data)
        for value in random.sample(range(-10, 110), 10):
            sl_idx = sl.bisect_left(value)
            ref_idx = bisect.bisect_left(ref, value)
            assert sl_idx == ref_idx, f'Mismatch for value {value}: SL={sl_idx}, ref={ref_idx}'

def test_bisect_left_agrees_with_contains():
    """bisect_left should indicate containment correctly."""
    sl = SortedList([1, 2, 3, 4, 5])
    for value in range(-1, 6):
        if sl.bisect_left(value) < len(sl):
            pos = sl.bisect_left(value)
            if pos < len(sl) and sl[pos] == value:
                assert value in sl
            else:
                assert value not in sl

def test_irange_agrees_with_contains():
    """irange should only include values that are in the list."""
    sl = SortedList([1, 2, 3, 4, 5])
    it = sl.irange(1, 5, inclusive=(True, True))
    result = list(it)
    for value in result:
        assert value in sl

def test_len_agrees_with_sum_count():
    """__len__ should equal sum of counts."""
    sl = SortedList([1, 2, 2, 3, 3, 3, 4])
    total = sum((sl.count(x) for x in sl))
    assert len(sl) == total
