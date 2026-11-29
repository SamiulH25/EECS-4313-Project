from sortedcontainers import *
from sortedcontainers import SortedList

def test_delitem_slice_at_boundary():
    """Test delitem at exact boundaries"""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    del sl[0:1]
    assert list(sl) == ['b', 'c', 'd', 'e']

def test_delitem_slice_at_end_boundary():
    """Test delitem where stop equals len (optimization path)"""
    sl = SortedList(['a', 'b', 'c', 'd', 'e'])
    del sl[:4]
    assert list(sl) == ['e']
