import random
from sortedcontainers import *
from sortedcontainers import SortedList

def prop_discard_multi_list(r):
    """discard should work even when list is split into multiple sublists"""
    sl = SortedList()
    for i in range(100, 200):
        sl.add(i)
    assert len(sl._lists) > 1, 'Expected multiple sublists'
    for val in [150, 160, 170, 180, 190]:
        if val in sl:
            sl.discard(val)
            assert val not in sl, f'discard({val}) failed'

def test_discard_multi_list_simple():
    """Simple test: discard from a multi-sublist SortedList"""
    sl = SortedList()
    for i in range(0, 10):
        sl.add(i)
    for i in range(10, 20):
        sl.add(i)
    assert 5 in sl
    sl.discard(5)
    assert 5 not in sl, 'discard(5) failed'
    assert 15 in sl
    sl.discard(15)
    assert 15 not in sl, 'discard(15) failed'

def test_discard_first_sublist():
    """Discard from first sublist"""
    sl = SortedList()
    sl.add(1)
    sl.add(2)
    sl.add(3)
    sl.add(10)
    sl.add(20)
    sl.add(30)
    assert 2 in sl
    sl.discard(2)
    assert 2 not in sl

def test_discard_last_sublist():
    """Discard from last sublist"""
    sl = SortedList()
    sl.add(1)
    sl.add(2)
    sl.add(3)
    sl.add(10)
    sl.add(20)
    sl.add(30)
    assert 30 in sl
    sl.discard(30)
    assert 30 not in sl

def test_discard_exact_boundary():
    """Discard value at boundary between sublists"""
    sl = SortedList()
    sl.add(1)
    sl.add(2)
    sl.add(3)
    sl.add(4)
    sl.add(5)
    assert 4 in sl
    sl.discard(4)
    assert 4 not in sl
