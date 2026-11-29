from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_boundary():
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    original_len = len(sl)
    del sl[4:10]
    assert len(sl) == original_len - 6, f'Expected {original_len - 6}, got {len(sl)}'
    assert list(sl) == [1, 2, 3, 4], f'Expected [1, 2, 3, 4], got {list(sl)}'

def test_delitem_slice_boundary_exact():
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    original_len = len(sl)
    del sl[0:5]
    assert len(sl) == original_len - 5, f'Expected {original_len - 5}, got {len(sl)}'
    assert list(sl) == [6, 7, 8, 9, 10], f'Expected [6, 7, 8, 9, 10], got {list(sl)}'

def test_delitem_slice_boundary_exact2():
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    original_len = len(sl)
    del sl[5:10]
    assert len(sl) == original_len - 5, f'Expected {original_len - 5}, got {len(sl)}'
    assert list(sl) == [1, 2, 3, 4, 5], f'Expected [1, 2, 3, 4, 5], got {list(sl)}'

def test_delitem_slice_boundary_exact3():
    sl = SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    original_len = len(sl)
    del sl[9:10]
    assert len(sl) == original_len - 1, f'Expected {original_len - 1}, got {len(sl)}'
    assert list(sl) == [1, 2, 3, 4, 5, 6, 7, 8, 9], f'Expected [1, 2, 3, 4, 5, 6, 7, 8, 9], got {list(sl)}'
