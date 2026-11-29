"""Final tests for contains bugs - SortedList and SortedSet"""
import pytest
import sortedcontainers

def test_sortedlist_contains_basic():
    """Basic contains test - 3 should be in [1,2,3,4,5]"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5])
    assert 3 in sl, '3 should be in SortedList([1,2,3,4,5])'

def test_sortedlist_contains_two_lists():
    """Two lists in the sorted list structure"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert 5 in sl
    assert 10 in sl
    assert 1 in sl

def test_sortedlist_contains_after_remove():
    """Contains works after remove"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5])
    sl.remove(3)
    assert 3 not in sl
    assert 1 in sl

def test_sortedlist_contains_float():
    """Float values"""
    sl = sortedcontainers.SortedList([1.0, 2.5, 3.0])
    assert 2.5 in sl
    assert 2.6 not in sl

def test_sortedlist_contains_large_value():
    """Large values"""
    sl = sortedcontainers.SortedList([1000000, 2000000, 3000000])
    assert 2000000 in sl
    assert 1000001 not in sl

def test_sortedlist_contains_negative():
    """Negative values"""
    sl = sortedcontainers.SortedList([-5, -2, 0, 3, 7])
    assert -2 in sl
    assert -1 not in sl

def test_sortedlist_contains_all_maxes():
    """Test when all lists have maxes"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5])
    for i in range(6, 100):
        sl.add(i)
    assert 50 in sl
    assert 100 in sl

def test_sortedset_contains_basic():
    """Basic contains test - 3 should be in [1,2,3,4,5]"""
    ss = sortedcontainers.SortedSet([1, 2, 3, 4, 5])
    assert 3 in ss, '3 should be in SortedSet([1,2,3,4,5])'

def test_sortedset_contains_not_present():
    """6 should not be in [1,2,3,4,5]"""
    ss = sortedcontainers.SortedSet([1, 2, 3, 4, 5])
    assert 6 not in ss, '6 should not be in SortedSet([1,2,3,4,5])'

def test_sortedset_contains_empty():
    """Empty set should not contain anything"""
    ss = sortedcontainers.SortedSet()
    assert 1 not in ss, '1 should not be in empty SortedSet'

def test_sortedset_contains_one_element():
    """Single element set"""
    ss = sortedcontainers.SortedSet([42])
    assert 42 in ss, '42 should be in SortedSet([42])'
    assert 43 not in ss, '43 should not be in SortedSet([42])'

def test_sortedset_contains_after_add():
    """Contains works after add"""
    ss = sortedcontainers.SortedSet([1, 2, 3])
    ss.add(4)
    assert 4 in ss

def test_sortedset_contains_after_discard():
    """Contains works after discard"""
    ss = sortedcontainers.SortedSet([1, 2, 3, 4, 5])
    ss.discard(3)
    assert 3 not in ss
    assert 1 in ss

def test_sortedset_contains_float():
    """Float values"""
    ss = sortedcontainers.SortedSet([1.0, 2.5, 3.0])
    assert 2.5 in ss
    assert 2.6 not in ss

def test_sortedset_contains_string():
    """String values"""
    ss = sortedcontainers.SortedSet(['a', 'b', 'c'])
    assert 'b' in ss
    assert 'd' not in ss

def test_sortedset_contains_large_value():
    """Large values"""
    ss = sortedcontainers.SortedSet([1000000, 2000000, 3000000])
    assert 2000000 in ss
    assert 1000001 not in ss

def test_sortedset_contains_negative():
    """Negative values"""
    ss = sortedcontainers.SortedSet([-5, -2, 0, 3, 7])
    assert -2 in ss
    assert -1 not in ss

def test_sortedset_contains_property():
    """Property: x in ss iff x in set(ss)"""
    import random
    r = random.Random(42)
    ss = sortedcontainers.SortedSet()
    for _ in range(100):
        x = r.randint(-100, 100)
        if r.random() < 0.5:
            ss.add(x)
        else:
            ss.discard(x)
        assert (x in ss) == (x in set(ss)), f'Property failed for {x}'
