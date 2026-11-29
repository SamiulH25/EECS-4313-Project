import random
from sortedcontainers import *
from sortedcontainers import SortedList

def prop_delitem_slice_full(r):
    """Test __delitem__ with slice that deletes the whole list."""
    sl = SortedList(range(100))
    del sl[:]
    assert len(sl) == 0

def prop_delitem_slice_start_end(r):
    """Test __delitem__ with slice that deletes part of the list."""
    sl = SortedList(range(100))
    del sl[10:30]
    assert len(sl) == 90
    assert list(sl[:10]) == list(range(10))
    assert list(sl[10:90]) == list(range(30, 100))

def prop_delitem_slice_start_only(r):
    """Test __delitem__ with slice that deletes from start."""
    sl = SortedList(range(100))
    del sl[:10]
    assert len(sl) == 90
    assert list(sl[:10]) == list(range(10, 100))

def prop_delitem_slice_end_only(r):
    """Test __delitem__ with slice that deletes to end."""
    sl = SortedList(range(100))
    del sl[90:]
    assert len(sl) == 90
    assert list(sl[:10]) == list(range(10))

def prop_delitem_slice_step(r):
    """Test __delitem__ with slice with step."""
    sl = SortedList(range(100))
    del sl[::2]
    assert len(sl) == 50
    assert list(sl) == list(range(1, 100, 2))

def prop_getitem_slice_full(r):
    """Test __getitem__ with slice that gets the whole list."""
    sl = SortedList(range(100))
    result = sl[:]
    assert len(result) == 100
    assert result == list(range(100))

def prop_getitem_slice_start_end(r):
    """Test __getitem__ with slice that gets part of the list."""
    sl = SortedList(range(100))
    result = sl[10:30]
    assert len(result) == 20
    assert result == list(range(10, 30))

def prop_getitem_slice_start_only(r):
    """Test __getitem__ with slice that gets from start."""
    sl = SortedList(range(100))
    result = sl[:10]
    assert len(result) == 10
    assert result == list(range(10))

def prop_getitem_slice_end_only(r):
    """Test __getitem__ with slice that gets to end."""
    sl = SortedList(range(100))
    result = sl[90:]
    assert len(result) == 10
    assert result == list(range(90, 100))

def prop_getitem_slice_step(r):
    """Test __getitem__ with slice with step."""
    sl = SortedList(range(100))
    result = sl[::2]
    assert len(result) == 50
    assert result == list(range(0, 100, 2))

def prop_getitem_slice_negative_step(r):
    """Test __getitem__ with slice with negative step."""
    sl = SortedList(range(100))
    result = sl[::-1]
    assert len(result) == 100
    assert result == list(range(99, -1, -1))

def prop_getitem_slice_negative_step_part(r):
    """Test __getitem__ with slice with negative step part."""
    sl = SortedList(range(100))
    result = sl[90:50:-1]
    assert len(result) == 41
    assert result == list(range(90, 49, -1))

def prop_getitem_slice_equal_start_stop(r):
    """Test __getitem__ with slice where start == stop."""
    sl = SortedList(range(100))
    result = sl[10:10]
    assert len(result) == 0
    assert result == []

def prop_getitem_slice_equal_start_stop_negative_step(r):
    """Test __getitem__ with slice where start == stop with negative step."""
    sl = SortedList(range(100))
    result = sl[10:10:-1]
    assert len(result) == 0
    assert result == []

def prop_getitem_slice_start_equals_len(r):
    """Test __getitem__ with slice where start == len."""
    sl = SortedList(range(100))
    result = sl[100:200]
    assert len(result) == 0
    assert result == []

def prop_getitem_slice_stop_equals_len(r):
    """Test __getitem__ with slice where stop == len."""
    sl = SortedList(range(100))
    result = sl[90:100]
    assert len(result) == 10
    assert result == list(range(90, 100))

def prop_getitem_slice_start_equals_len_negative_step(r):
    """Test __getitem__ with slice where start == len with negative step."""
    sl = SortedList(range(100))
    result = sl[100:0:-1]
    assert len(result) == 100
    assert result == list(range(99, -1, -1))

def prop_getitem_slice_stop_equals_len_negative_step(r):
    """Test __getitem__ with slice where stop == len with negative step."""
    sl = SortedList(range(100))
    result = sl[90:100:-1]
    assert len(result) == 0
    assert result == []

def prop_getitem_slice_start_stop_diff(r):
    """Test __getitem__ with slice where start and stop are different."""
    sl = SortedList(range(100))
    result = sl[10:30]
    assert len(result) == 20
    assert result == list(range(10, 30))

def prop_getitem_slice_start_stop_diff_negative_step(r):
    """Test __getitem__ with slice where start and stop are different with negative step."""
    sl = SortedList(range(100))
    result = sl[90:50:-1]
    assert len(result) == 41
    assert result == list(range(90, 49, -1))

def test_prop_delitem_slice_end_only_seed0():
    prop_delitem_slice_end_only(random.Random(0))

def test_prop_delitem_slice_end_only_seed1():
    prop_delitem_slice_end_only(random.Random(1))
