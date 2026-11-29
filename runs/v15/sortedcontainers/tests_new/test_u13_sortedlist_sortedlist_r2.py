"""Tests for SortedList.irange, __len__, bisect_left, bisect_right."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from hypothesis import strategies as strat
import random
from sortedcontainers import SortedList

def bisect_left_ref(lst, value):
    """Standard bisect_left behavior."""
    import bisect as _bisect
    return _bisect.bisect_left([x for sublist in lst._lists for x in sublist], value)

def bisect_right_ref(lst, value):
    """Standard bisect_right behavior."""
    import bisect as _bisect
    return _bisect.bisect_right([x for sublist in lst._lists for x in sublist], value)

def irange_ref(sl, minimum=None, maximum=None, inclusive=(True, True), reverse=False):
    """Reference implementation of irange."""
    result = []
    for val in sl:
        if minimum is not None:
            if inclusive[0]:
                if val < minimum:
                    continue
            elif val <= minimum:
                continue
        if maximum is not None:
            if inclusive[1]:
                if val > maximum:
                    continue
            elif val >= maximum:
                continue
        result.append(val)
    if reverse:
        result.reverse()
    return result

def len_ref(sl):
    """Reference len."""
    return len(list(sl))

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_irange_inclusive_exclusive(r):
    """Test all inclusive/exclusive combinations for irange."""
    sl = SortedList(r)
    for inc_min, inc_max in [(True, True), (True, False), (False, True), (False, False)]:
        if r:
            it = sl.irange(minimum=r[0], inclusive=(inc_min, inc_max))
            expected = irange_ref(sl, minimum=r[0], inclusive=(inc_min, inc_max))
            assert list(it) == expected, f'Failed for min={r[0]}, inc_min={inc_min}, inc_max={inc_max}'
        if r:
            it = sl.irange(maximum=r[-1], inclusive=(inc_min, inc_max))
            expected = irange_ref(sl, maximum=r[-1], inclusive=(inc_min, inc_max))
            assert list(it) == expected, f'Failed for max={r[-1]}, inc_min={inc_min}, inc_max={inc_max}'
        if r:
            it = sl.irange(minimum=r[0], maximum=r[-1], inclusive=(inc_min, inc_max))
            expected = irange_ref(sl, minimum=r[0], maximum=r[-1], inclusive=(inc_min, inc_max))
            assert list(it) == expected, f'Failed for min={r[0]}, max={r[-1]}, inc_min={inc_min}, inc_max={inc_max}'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_bisect_empty_list(r):
    """Test bisect methods on empty list."""
    sl = SortedList(r)
    assert sl.bisect_left(0) == 0, f'bisect_left on empty should return 0, got {sl.bisect_left(0)}'
    assert sl.bisect_right(0) == 0, f'bisect_right on empty should return 0, got {sl.bisect_right(0)}'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_len_after_operations(r):
    """Test __len__ after various operations."""
    sl = SortedList(r)
    original_len = len(sl)
    assert len(sl) == original_len, 'Initial length mismatch'
    for i in range(10):
        sl.add(i * 100)
    assert len(sl) == original_len + 10, f'Length after adds: expected {original_len + 10}, got {len(sl)}'
    for i in range(min(5, len(sl))):
        sl.pop()
    assert len(sl) == original_len + 10 - 5, f'Length after removes: expected {original_len + 5}, got {len(sl)}'
    sl.clear()
    assert len(sl) == 0, f'Length after clear: expected 0, got {len(sl)}'

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=50))
def prop_bisect_consistency(r):
    """Test that bisect_left and bisect_right are consistent with list operations."""
    sl = SortedList(r)
    flat = list(sl)
    for val in [-100, -1, 0, 1, 100, 200]:
        pos = sl.bisect_left(val)
        test_list = list(sl)
        test_list.insert(pos, val)
        assert test_list == sorted(test_list), f'bisect_left({val})={pos} breaks sorted order'
    for val in [-100, -1, 0, 1, 100, 200]:
        pos = sl.bisect_right(val)
        test_list = list(sl)
        test_list.insert(pos, val)
        assert test_list == sorted(test_list), f'bisect_right({val})={pos} breaks sorted order'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_irange_empty_list(r):
    """Test irange on empty list."""
    sl = SortedList(r)
    assert list(sl.irange()) == [], f'irange on empty should return [], got {list(sl.irange())}'
    assert list(sl.irange(minimum=0)) == [], f'irange(min=0) on empty should return [], got {list(sl.irange(minimum=0))}'
    assert list(sl.irange(maximum=0)) == [], f'irange(max=0) on empty should return [], got {list(sl.irange(maximum=0))}'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_irange_boundary(r):
    """Test irange at boundaries."""
    sl = SortedList(r)
    assert list(sl.irange()) == list(sl), 'irange() with no args should return all'
    if r:
        assert list(sl.irange(maximum=r[-1])) == list(sl), 'irange(max=r[-1]) should return all'
    if r:
        assert list(sl.irange(minimum=r[0])) == list(sl), 'irange(min=r[0]) should return all'
    assert list(sl.irange(minimum=None, maximum=None)) == list(sl), 'irange(None, None) should return all'

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=50))
def prop_bisect_with_duplicates(r):
    """Test bisect with duplicate values."""
    sl = SortedList(r)
    flat = list(sl)
    for val in flat:
        count = flat.count(val)
        if count > 1:
            left_pos = sl.bisect_left(val)
            right_pos = sl.bisect_right(val)
            assert left_pos <= flat.index(val), f'bisect_left({val}) should be at first occurrence'
            assert right_pos > flat.index(val) + count - 1, f'bisect_right({val}) should be after last occurrence'
            assert right_pos - left_pos == count, f'bisect_right - bisect_left should equal count for {val}'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_irange_with_duplicates(r):
    """Test irange with duplicate values."""
    sl = SortedList(r)
    for val in set(r):
        if val is not None:
            it = sl.irange(minimum=val, maximum=val, inclusive=(True, True))
            result = list(it)
            assert val in result, f'irange({val}, {val}, inclusive=True, True) should include {val}'
            assert result.count(val) == r.count(val), f'irange should include all {val} occurrences'

@given(st.lists(st.integers(-100, 100), min_size=0, max_size=50))
def prop_len_matches_iter_len(r):
    """Test that len() matches len(list(sl))."""
    sl = SortedList(r)
    assert len(sl) == len(list(sl)), 'len(sl) should match len(list(sl))'
    for i in range(10):
        sl.add(i * 10)
    assert len(sl) == len(list(sl)), 'len(sl) should match len(list(sl)) after adds'
    for i in range(min(5, len(sl))):
        sl.pop()
    assert len(sl) == len(list(sl)), 'len(sl) should match len(list(sl)) after pops'

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=50))
def prop_bisect_left_boundary_values(r):
    """Test bisect_left at boundary values."""
    sl = SortedList(r)
    flat = list(sl)
    assert sl.bisect_left(-1000) == 0, 'bisect_left below min should return 0'
    assert sl.bisect_left(1000) == len(sl), 'bisect_left above max should return len'
    assert sl.bisect_left(flat[0]) == 0, 'bisect_left at first element should return 0'
    assert sl.bisect_left(flat[-1]) <= len(flat), 'bisect_left at last element should be valid'

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=50))
def prop_bisect_right_boundary_values(r):
    """Test bisect_right at boundary values."""
    sl = SortedList(r)
    flat = list(sl)
    assert sl.bisect_right(-1000) == 0, 'bisect_right below min should return 0'
    assert sl.bisect_right(1000) == len(sl), 'bisect_right above max should return len'
    assert sl.bisect_right(flat[0]) >= 0, 'bisect_right at first element should be valid'
    assert sl.bisect_right(flat[-1]) <= len(flat), 'bisect_right at last element should be valid'

@given(st.lists(st.integers(-100, 100), min_size=1, max_size=50))
def prop_irange_reverse_order(r):
    """Test irange with reverse=True."""
    sl = SortedList(r)
    if len(sl) >= 2:
        min_val = r[0] if r else 0
        max_val = r[-1] if r else 0
        it = sl.irange(minimum=min_val, maximum=max_val, inclusive=(True, True), reverse=True)
        result = list(it)
        assert result == list(reversed(result)), 'irange with reverse=True should yield in reverse'

def test_bisect_left_empty():
    """Test bisect_left on empty list returns 0."""
    sl = SortedList()
    assert sl.bisect_left(0) == 0, f'Expected 0 for empty list, got {sl.bisect_left(0)}'
