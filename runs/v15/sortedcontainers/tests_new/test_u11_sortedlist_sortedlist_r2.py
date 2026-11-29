"""Tests for SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__."""
from sortedcontainers import *
import pytest
import random
from sortedcontainers import SortedList
import hypothesis
from hypothesis import given, settings, strategies as st

def prop_delitem_step_not_one(r: random.Random):
    """delitem with step != 1 should work correctly (not enter step==1 optimization)."""
    sl = SortedList(range(20))
    sl_copy = SortedList(range(20))
    del sl[::2]
    expected = list(range(10))
    assert list(sl) == expected, f'Step=2 delitem failed: got {list(sl)}, expected {expected}'
    sl_copy = SortedList(range(20))
    del sl_copy[::-1]
    expected = list(range(20))
    assert list(sl_copy) == expected, f'Step=-1 delitem failed: got {list(sl_copy)}, expected {expected}'

def prop_getitem_step_not_one(r: random.Random):
    """getitem with step != 1 should work correctly (not enter step==1 optimization)."""
    sl = SortedList(range(20))
    expected = list(range(0, 20, 2))
    result = sl[::2]
    assert result == expected, f'Step=2 getitem failed: got {result}, expected {expected}'
    result = sl[5:10:-1]
    assert result == [], f'Step=-1 with start<=stop failed: got {result}, expected []'
    result = sl[10:0:-1]
    expected = list(range(10, 0, -1))
    assert result == expected, f'Step=-1 with start>stop failed: got {result}, expected {expected}'

def prop_getitem_negative_index_boundary(r: random.Random):
    """Negative index boundary cases should work correctly."""
    sl = SortedList(range(10))
    assert sl[-1] == 9, f'Index=-1 failed: got {sl[-1]}, expected 9'
    assert sl[-10] == 0, f'Index=-len failed: got {sl[-10]}, expected 0'
    with pytest.raises(IndexError):
        sl[-11]

def prop_getitem_empty_list(r: random.Random):
    """Empty list getitem should raise IndexError."""
    sl = SortedList()
    with pytest.raises(IndexError):
        sl[0]
    with pytest.raises(IndexError):
        sl[-1]
    result = sl[:]
    assert result == [], f'Empty slice failed: got {result}, expected []'

def prop_getitem_cross_list_slice_boundary(r: random.Random):
    """Cross-list slice should work at boundaries."""
    sl = SortedList(range(1000))
    result = sl[500:510]
    expected = list(range(500, 510))
    assert result == expected, f'Cross-list slice boundary failed: got {result}, expected {expected}'
    result = sl[490:500]
    expected = list(range(490, 500))
    assert result == expected, f'Cross-list slice end boundary failed: got {result}, expected {expected}'

def prop_getitem_full_slice_not_optimized(r: random.Random):
    """Full slice (start=0, stop=len) should work correctly."""
    sl = SortedList(range(50))
    result = sl[:]
    expected = list(range(50))
    assert result == expected, f'Full slice failed: got {result}, expected {expected}'
    result = sl[0:50]
    assert result == expected, f'Explicit full slice failed: got {result}, expected {expected}'

def prop_getitem_single_element_slice(r: random.Random):
    """Single element slice should work correctly."""
    sl = SortedList(range(10))
    result = sl[5:6]
    assert result == [5], f'Single element slice failed: got {result}, expected [5]'
    result = sl[9:10]
    assert result == [9], f'Single element slice at end failed: got {result}, expected [9]'

def prop_delitem_multiple_items_boundary(r: random.Random):
    """Delete multiple items at boundaries should work correctly."""
    sl = SortedList(range(20))
    del sl[:5]
    expected = list(range(5, 20))
    assert list(sl) == expected, f'Delete from start failed: got {list(sl)}, expected {expected}'
    sl2 = SortedList(range(20))
    del sl2[15:]
    expected = list(range(15))
    assert list(sl2) == expected, f'Delete from end failed: got {list(sl2)}, expected {expected}'
    sl3 = SortedList(range(20))
    del sl3[5:15]
    expected = list(range(5)) + list(range(15, 20))
    assert list(sl3) == expected, f'Delete middle failed: got {list(sl3)}, expected {expected}'

def prop_getitem_slice_step_minus_one_boundary(r: random.Random):
    """Step=-1 slice at boundaries should work correctly."""
    sl = SortedList(range(10))
    result = sl[::-1]
    expected = list(range(10))[::-1]
    assert result == expected, f'Reversed full list failed: got {result}, expected {expected}'
    result = sl[3:8:-1]
    assert result == [], f'Reversed partial with start<=stop failed: got {result}, expected []'
    result = sl[8:3:-1]
    expected = [8, 7, 6, 5, 4]
    assert result == expected, f'Reversed partial with start>stop failed: got {result}, expected {expected}'

def prop_getitem_negative_index_range(r: random.Random):
    """Negative index range should work correctly."""
    sl = SortedList(range(20))
    assert sl[-1] == 19
    assert sl[-2] == 18
    assert sl[-5] == 15
    result = sl[-5:-2]
    expected = [15, 16, 17]
    assert result == expected, f'Negative index slice failed: got {result}, expected {expected}'
    result = sl[-10:-7]
    expected = [10, 11, 12]
    assert result == expected, f'Negative index slice boundary failed: got {result}, expected {expected}'

def prop_getitem_index_zero_and_negative_one(r: random.Random):
    """Index 0 and -1 should work correctly."""
    sl = SortedList(range(10))
    assert sl[0] == 0
    assert sl[-1] == 9
    sl2 = SortedList(['a', 'b', 'c', 'd', 'e'])
    assert sl2[0] == 'a'
    assert sl2[-1] == 'e'

def test_delitem_multiple_items_boundary():
    """Delete multiple items at various boundaries should work correctly."""
    sl = SortedList(range(20))
    del sl[:5]
    assert list(sl) == list(range(5, 20))
    sl2 = SortedList(range(20))
    del sl2[15:]
    assert list(sl2) == list(range(15))
    sl3 = SortedList(range(20))
    del sl3[5:15]
    assert list(sl3) == list(range(5)) + list(range(15, 20))
