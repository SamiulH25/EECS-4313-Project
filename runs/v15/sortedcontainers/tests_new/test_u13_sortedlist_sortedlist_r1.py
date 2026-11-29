"""Tests for SortedList.irange, __len__, bisect_left, bisect_right.

Focus on risk points:
- L1101, L1186, L1218: not _maxes check
- L1109, L1131: minimum/maximum is None handling
- L1110, L1111: min_pos=0, min_idx=0
- L1116, L1123, L1138, L1146: min_pos/max_pos == len(_maxes)
- L1139, L1147: max_pos -= 1 decrement
- L1191, L1223: pos == len(_maxes) for bisect
"""
from sortedcontainers import *
import random
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sortedcontainers import SortedList

def prop_irange_empty_list(r):
    """irange on empty list should return empty iterator."""
    sl = SortedList()
    it = sl.irange()
    result = list(it)
    assert result == [], f'Expected empty list, got {result}'

def prop_irange_inclusive_defaults(r):
    """irange with no args should include all elements."""
    data = list(range(r.randint(0, 20)))
    sl = SortedList(data)
    it = sl.irange()
    result = list(it)
    expected = list(sl)
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_min_max_inclusive(r):
    """irange with inclusive=True (default) should include boundaries."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum, maximum = (r.choice(data), r.choice(data))
    it = sl.irange(minimum, maximum, inclusive=(True, True))
    result = list(it)
    expected = [x for x in sl if minimum <= x <= maximum]
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_min_exclusive(r):
    """irange with inclusive=(False, True) should exclude minimum."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum = r.choice(data)
    maximum = r.choice([x for x in data if x != minimum])
    it = sl.irange(minimum, maximum, inclusive=(False, True))
    result = list(it)
    expected = [x for x in sl if minimum < x <= maximum]
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_max_exclusive(r):
    """irange with inclusive=(True, False) should exclude maximum."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum = r.choice(data)
    maximum = r.choice([x for x in data if x != minimum])
    it = sl.irange(minimum, maximum, inclusive=(True, False))
    result = list(it)
    expected = [x for x in sl if minimum <= x < maximum]
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_both_exclusive(r):
    """irange with inclusive=(False, False) should exclude both boundaries."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum = r.choice(data)
    maximum = r.choice([x for x in data if x != minimum])
    it = sl.irange(minimum, maximum, inclusive=(False, False))
    result = list(it)
    expected = [x for x in sl if minimum < x < maximum]
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_reverse_order(r):
    """irange with reverse=True should yield values in descending order."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum, maximum = (r.choice(data), r.choice(data))
    it = sl.irange(minimum, maximum, inclusive=(True, True), reverse=True)
    result = list(it)
    expected = sorted([x for x in sl if minimum <= x <= maximum], reverse=True)
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_min_none_boundary(r):
    """irange with minimum=None should start from beginning."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    maximum = r.choice(data)
    it = sl.irange(None, maximum, inclusive=(True, True))
    result = list(it)
    expected = [x for x in sl if x <= maximum]
    assert result == expected, f'Expected {expected}, got {result}'

def prop_irange_max_none_boundary(r):
    """irange with maximum=None should go to end."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum = r.choice(data)
    it = sl.irange(minimum, None, inclusive=(True, True))
    result = list(it)
    expected = [x for x in sl if x >= minimum]
    assert result == expected, f'Expected {expected}, got {result}'

def prop_bisect_left_empty(r):
    """bisect_left on empty list should return 0."""
    sl = SortedList()
    result = sl.bisect_left(42)
    assert result == 0, f'Expected 0 for empty list, got {result}'

def prop_bisect_left_single_element(r):
    """bisect_left on single element list."""
    sl = SortedList([r.randint(0, 100)])
    value = r.randint(0, 100)
    result = sl.bisect_left(value)
    import bisect
    expected = bisect.bisect_left(list(sl), value)
    assert result == expected, f'Expected {expected}, got {result}'

def prop_bisect_left_duplicates(r):
    """bisect_left should return index before any existing values."""
    sl = SortedList([r.randint(0, 10) for _ in range(r.randint(3, 10))])
    value = r.choice(sl)
    result = sl.bisect_left(value)
    assert sl[result] == value, f'Element at result index should be {value}'
    for i in range(result):
        assert sl[i] < value, f'Element at index {i} should be < {value}'

def prop_bisect_right_empty(r):
    """bisect_right on empty list should return 0."""
    sl = SortedList()
    result = sl.bisect_right(42)
    assert result == 0, f'Expected 0 for empty list, got {result}'

def prop_bisect_right_single_element(r):
    """bisect_right on single element list."""
    sl = SortedList([r.randint(0, 100)])
    value = r.randint(0, 100)
    result = sl.bisect_right(value)
    import bisect
    expected = bisect.bisect_right(list(sl), value)
    assert result == expected, f'Expected {expected}, got {result}'

def prop_bisect_right_duplicates(r):
    """bisect_right should return index after any existing values."""
    sl = SortedList([r.randint(0, 10) for _ in range(r.randint(3, 10))])
    value = r.choice(sl)
    result = sl.bisect_right(value)
    assert result > 0, f'Result should be > 0 for existing value'
    for i in range(result):
        assert sl[i] <= value, f'Element at index {i} should be <= {value}'

def prop_bisect_left_vs_bisect_right(r):
    """bisect_left and bisect_right should differ only when value exists."""
    sl = SortedList([r.randint(0, 10) for _ in range(r.randint(5, 20))])
    value = r.choice(sl)
    left = sl.bisect_left(value)
    right = sl.bisect_right(value)
    assert left <= right, f'bisect_left should be <= bisect_right'
    count = 0
    for i in range(left, right):
        if sl[i] == value:
            count += 1
    assert count > 0, f'Value {value} should exist in range [{left}, {right})'

def prop_len_empty(r):
    """__len__ on empty list should return 0."""
    sl = SortedList()
    assert len(sl) == 0, f'Expected 0, got {len(sl)}'

def prop_len_single_element(r):
    """__len__ on single element list should return 1."""
    sl = SortedList([r.randint(0, 100)])
    assert len(sl) == 1, f'Expected 1, got {len(sl)}'

def prop_len_matches_list_len(r):
    """__len__ should match len(list(sl))."""
    data = list(range(r.randint(0, 50)))
    sl = SortedList(data)
    assert len(sl) == len(list(sl)), f'Expected {len(list(sl))}, got {len(sl)}'

def prop_len_after_adds(r):
    """__len__ should reflect all adds."""
    sl = SortedList()
    for _ in range(r.randint(0, 20)):
        sl.add(r.randint(0, 100))
    assert len(sl) == sum((1 for _ in sl)), f'Expected {sum((1 for _ in sl))}, got {len(sl)}'

def prop_len_after_removes(r):
    """__len__ should decrease after removes."""
    sl = SortedList(range(r.randint(5, 20)))
    for _ in range(r.randint(1, len(sl))):
        sl.pop()
    assert len(sl) > 0, 'List should not be empty'
    assert len(sl) == sum((1 for _ in sl)), f'Expected {sum((1 for _ in sl))}, got {len(sl)}'

def prop_len_after_clear(r):
    """__len__ should be 0 after clear."""
    sl = SortedList(range(r.randint(5, 20)))
    sl.clear()
    assert len(sl) == 0, f'Expected 0 after clear, got {len(sl)}'

def prop_bisect_left_boundary_at_end(r):
    """bisect_left at end of list should return len."""
    sl = SortedList(range(r.randint(5, 20)))
    value = sl[-1] + 1
    result = sl.bisect_left(value)
    assert result == len(sl), f'Expected {len(sl)}, got {result}'

def prop_bisect_right_boundary_at_end(r):
    """bisect_right at end of list should return len."""
    sl = SortedList(range(r.randint(5, 20)))
    value = sl[-1] + 1
    result = sl.bisect_right(value)
    assert result == len(sl), f'Expected {len(sl)}, got {result}'

def prop_bisect_left_boundary_at_start(r):
    """bisect_left at start of list should return 0."""
    sl = SortedList(range(r.randint(5, 20)))
    value = sl[0] - 1
    result = sl.bisect_left(value)
    assert result == 0, f'Expected 0, got {result}'

def prop_bisect_right_boundary_at_start(r):
    """bisect_right at start of list should return 0."""
    sl = SortedList(range(r.randint(5, 20)))
    value = sl[0] - 1
    result = sl.bisect_right(value)
    assert result == 0, f'Expected 0, got {result}'

def prop_irange_boundary_min_equals_max(r):
    """irange with minimum equals maximum should return one element."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    value = r.choice(data)
    it = sl.irange(value, value, inclusive=(True, True))
    result = list(it)
    assert len(result) == 1, f'Expected 1 element, got {len(result)}'
    assert result[0] == value, f'Expected {value}, got {result[0]}'

def prop_irange_boundary_min_greater_than_max(r):
    """irange with minimum greater than maximum should return empty."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum, maximum = (r.choice(data), r.choice([x for x in data if x < minimum]))
    it = sl.irange(minimum, maximum, inclusive=(True, True))
    result = list(it)
    assert len(result) == 0, f'Expected empty, got {result}'

def prop_irange_boundary_max_less_than_min(r):
    """irange with maximum less than minimum should return empty."""
    data = list(range(r.randint(5, 20)))
    sl = SortedList(data)
    minimum, maximum = (r.choice(data), r.choice([x for x in data if x < minimum]))
    it = sl.irange(minimum, maximum, inclusive=(True, True))
    result = list(it)
    assert len(result) == 0, f'Expected empty, got {result}'

def prop_bisect_consistency_with_contains(r):
    """bisect_left should find element if it exists."""
    sl = SortedList([r.randint(0, 100) for _ in range(r.randint(5, 20))])
    value = r.choice(sl)
    idx = sl.bisect_left(value)
    assert sl[idx] == value, f'Element at bisect_left index should be {value}'

def prop_bisect_right_consistency_with_contains(r):
    """bisect_right should find element if it exists."""
    sl = SortedList([r.randint(0, 100) for _ in range(r.randint(5, 20))])
    value = r.choice(sl)
    idx = sl.bisect_right(value)
    assert idx > 0, f'bisect_right should be > 0 for existing value'
    assert sl[idx - 1] == value, f'Element before bisect_right index should be {value}'

def prop_irange_with_duplicates(r):
    """irange should handle duplicates correctly."""
    data = [r.randint(0, 10) for _ in range(r.randint(10, 30))]
    sl = SortedList(data)
    minimum, maximum = (r.choice(data), r.choice(data))
    it = sl.irange(minimum, maximum, inclusive=(True, True))
    result = list(it)
    expected = [x for x in sl if minimum <= x <= maximum]
    assert result == expected, f'Expected {expected}, got {result}'

def test_prop_bisect_left_empty_seed0():
    prop_bisect_left_empty(random.Random(0))

def test_prop_bisect_left_empty_seed1():
    prop_bisect_left_empty(random.Random(1))
