"""Tests for SortedList.irange, __len__, bisect_left, bisect_right"""
from sortedcontainers import *
import bisect
import random
from hypothesis import given, strategies as st
import pytest
from sortedcontainers import SortedList

def prop_bisect_left_empty_and_single(r: random.Random):
    """bisect_left on empty list should return 0, not 1"""
    rng = r
    sl = SortedList()
    assert sl.bisect_left(0) == 0, 'bisect_left on empty list should return 0'
    sl = SortedList([5])
    assert sl.bisect_left(5) == 0, 'bisect_left of existing value should be before it'
    assert sl.bisect_left(6) == 1, 'bisect_left above all values should be len'
    assert sl.bisect_left(4) == 0, 'bisect_left below all values should be 0'

def prop_bisect_right_empty_and_single(r: random.Random):
    """bisect_right on empty list should return 0"""
    rng = r
    sl = SortedList()
    assert sl.bisect_right(0) == 0, 'bisect_right on empty list should return 0'
    sl = SortedList([5])
    assert sl.bisect_right(5) == 1, 'bisect_right of existing value should be after it'
    assert sl.bisect_right(6) == 1, 'bisect_right above all values should be len'
    assert sl.bisect_right(4) == 0, 'bisect_right below all values should be 0'

def prop_bisect_matches_stdlib(r: random.Random):
    """SortedList bisect methods should match bisect module for simple lists"""
    rng = r
    for _ in range(200):
        n = rng.randint(0, 50)
        values = sorted(rng.choices(range(-100, 100), k=n))
        sl = SortedList(values)
        for v in rng.choices(range(-200, 200), k=10):
            expected_left = bisect.bisect_left(values, v)
            expected_right = bisect.bisect_right(values, v)
            assert sl.bisect_left(v) == expected_left, f'bisect_left mismatch at {v}'
            assert sl.bisect_right(v) == expected_right, f'bisect_right mismatch at {v}'

def prop_len_matches_list_len(r: random.Random):
    """__len__ should match len(list(sl))"""
    rng = r
    for _ in range(200):
        n = rng.randint(0, 100)
        values = sorted(rng.choices(range(-100, 100), k=n))
        sl = SortedList(values)
        assert sl.__len__() == len(values), f'__len__ mismatch: {sl.__len__()} vs {len(values)}'
        assert len(sl) == len(values), f'len(sl) mismatch'

def prop_len_after_operations(r: random.Random):
    """__len__ should stay consistent after add/remove operations"""
    rng = r
    sl = SortedList()
    for _ in range(50):
        val = rng.randint(-50, 50)
        sl.add(val)
        assert sl.__len__() == len(list(sl)), f'__len__ mismatch after add'
    for _ in range(50):
        if sl:
            sl.pop()
            assert sl.__len__() == len(list(sl)), f'__len__ mismatch after pop'

def prop_irange_inclusive_bounds(r: random.Random):
    """irange with inclusive=True should include boundary values"""
    rng = r
    for _ in range(200):
        values = sorted(rng.choices(range(-50, 50), k=20))
        sl = SortedList(values)
        for min_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
            for max_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
                if min_val > max_val:
                    continue
                inclusive = (True, True)
                result = list(sl.irange(min_val, max_val, inclusive=inclusive))
                expected = [v for v in values if min_val <= v <= max_val]
                assert result == expected, f'irange inclusive mismatch: {result} vs {expected}'

def prop_irange_exclusive_bounds(r: random.Random):
    """irange with inclusive=False should exclude boundary values"""
    rng = r
    for _ in range(200):
        values = sorted(rng.choices(range(-50, 50), k=20))
        sl = SortedList(values)
        for min_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
            for max_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
                if min_val > max_val:
                    continue
                inclusive = (False, False)
                result = list(sl.irange(min_val, max_val, inclusive=inclusive))
                expected = [v for v in values if min_val < v < max_val]
                assert result == expected, f'irange exclusive mismatch: {result} vs {expected}'

def prop_irange_mixed_bounds(r: random.Random):
    """irange with mixed inclusive/exclusive should work correctly"""
    rng = r
    for _ in range(200):
        values = sorted(rng.choices(range(-50, 50), k=20))
        sl = SortedList(values)
        inclusive = (True, False)
        for min_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
            for max_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
                if min_val > max_val:
                    continue
                result = list(sl.irange(min_val, max_val, inclusive=inclusive))
                expected = [v for v in values if min_val <= v < max_val]
                assert result == expected, f'irange mixed (min_inclusive, max_exclusive) mismatch: {result} vs {expected}'
        inclusive = (False, True)
        for min_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
            for max_val in rng.choices(values + [min(values) - 1, max(values) + 1], k=5):
                if min_val > max_val:
                    continue
                result = list(sl.irange(min_val, max_val, inclusive=inclusive))
                expected = [v for v in values if min_val < v <= max_val]
                assert result == expected, f'irange mixed (min_exclusive, max_inclusive) mismatch: {result} vs {expected}'

def prop_irange_none_bounds(r: random.Random):
    """irange with None bounds should return all values"""
    rng = r
    for _ in range(200):
        values = sorted(rng.choices(range(-50, 50), k=20))
        sl = SortedList(values)
        result = list(sl.irange())
        assert result == values, f'irange() with None bounds should return all: {result} vs {values}'

def prop_irange_empty_list(r: random.Random):
    """irange on empty list should return empty iterator"""
    rng = r
    for _ in range(100):
        sl = SortedList()
        assert list(sl.irange()) == []
        assert list(sl.irange(min=0, max=100)) == []
        assert list(sl.irange(min=0, max=100, inclusive=(True, True))) == []
        assert list(sl.irange(min=0, max=100, inclusive=(False, False))) == []

def prop_irange_single_element(r: random.Random):
    """irange on single element list should work correctly"""
    rng = r
    values = [5]
    sl = SortedList(values)
    assert list(sl.irange(5, 5)) == [5]
    assert list(sl.irange(5, 5, inclusive=(False, False))) == []
    assert list(sl.irange(4, 6)) == [5]
    assert list(sl.irange(4, 5)) == [5]
    assert list(sl.irange(5, 6)) == [5]
    assert list(sl.irange(4, 5, inclusive=(False, True))) == []
    assert list(sl.irange(5, 5, inclusive=(True, False))) == []

def test_bisect_left_empty_list():
    """bisect_left on empty list should return 0"""
    sl = SortedList()
    assert sl.bisect_left(0) == 0
    assert sl.bisect_left(100) == 0
