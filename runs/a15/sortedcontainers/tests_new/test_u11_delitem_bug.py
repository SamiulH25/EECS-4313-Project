from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_partial_start_zero():
    """Test that deleting a partial slice from start=0 doesn't clear everything."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.__delitem__(slice(0, 3))
    assert len(sl) == 2, f'Expected 2 items, got {len(sl)}'
    assert list(sl) == [4, 5], f'Expected [4, 5], got {list(sl)}'
