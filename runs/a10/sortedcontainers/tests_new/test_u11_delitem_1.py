from sortedcontainers import *
from sortedcontainers import SortedList

def prop_delitem_boundary():
    """Test that __delitem__ with slice handles boundary correctly."""
    r = random.Random(42)
    for seed in range(200):
        sl = SortedList(range(100))
        for size in range(1, 20):
            start = r.randint(0, max(0, 100 - size))
            stop = start + size
            pass

def test_delitem_slice_boundary_plus_one():
    """Test __delitem__ with slice when len == 8 * (stop - start) + 1."""
    size = 10
    sl = SortedList(range(81))
    expected = list(range(10, 81))
    del sl[0:10]
    assert list(sl) == expected, f'Expected {expected}, got {list(sl)}'

def test_delitem_slice_boundary_minus_one():
    """Test __delitem__ with slice when len == 8 * (stop - start) - 1."""
    size = 10
    sl = SortedList(range(79))
    expected = list(range(10, 79))
    del sl[0:10]
    assert list(sl) == expected, f'Expected {expected}, got {list(sl)}'
