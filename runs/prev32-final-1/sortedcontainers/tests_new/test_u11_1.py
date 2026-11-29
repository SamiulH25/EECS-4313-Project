import random
from sortedcontainers import *
from sortedcontainers import SortedList

def prop_delitem_boundary(r):
    """Test __delitem__ boundary conditions."""
    for _ in range(200):
        sl = SortedList(range(100))
        start = r.randint(0, 50)
        stop = r.randint(start + 1, 100)
        original_len = len(sl)
        slice_len = stop - start
        if original_len <= 8 * slice_len:
            expected = list(range(0, start)) + list(range(stop, original_len))
            sl_copy = SortedList(range(100))
            del sl_copy[start:stop]
            assert list(sl_copy) == expected, f'Failed for start={start}, stop={stop}'

def prop_getitem_boundary(r):
    """Test __getitem__ boundary conditions."""
    for _ in range(200):
        sl = SortedList(range(100))
        start = r.randint(0, 50)
        stop = r.randint(start + 1, 100)
        expected = list(range(start, stop))
        result = sl[start:stop]
        assert list(result) == expected, f'Failed for start={start}, stop={stop}, got {list(result)}'

def test_prop_delitem_boundary_seed0():
    prop_delitem_boundary(random.Random(0))

def test_prop_delitem_boundary_seed1():
    prop_delitem_boundary(random.Random(1))
