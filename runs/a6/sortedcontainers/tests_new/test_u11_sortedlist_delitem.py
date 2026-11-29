from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_step_1_start_greater_than_0_stop_len():
    """Test __delitem__ with step=1, start > 0, stop=len."""
    sl = SortedList(range(10))
    del sl[3:10]
    assert list(sl) == list(range(3))

def test_delitem_slice_step_1_one_less_than_len():
    """Test __delitem__ with slice where stop is one less than length."""
    sl = SortedList(range(10))
    del sl[0:9]
    assert list(sl) == [9]
