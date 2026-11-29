from sortedcontainers import *
from sortedcontainers import SortedList

def test_discard_equal_elements():
    """Test discarding equal elements"""
    sl = SortedList()
    sl.add(1)
    sl.add(1)
    sl.discard(1)
    assert list(sl) == [1]

def test_contains_equal_elements():
    """Test contains with equal elements"""
    sl = SortedList()
    sl.add(1)
    sl.add(1)
    sl.add(1)
    assert 1 in sl

def test_count_equal_elements():
    """Test count with equal elements"""
    sl = SortedList()
    sl.add(1)
    sl.add(1)
    sl.add(1)
    assert sl.count(1) == 3
