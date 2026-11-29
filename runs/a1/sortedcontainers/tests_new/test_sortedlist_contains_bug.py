"""Tests for SortedList.__contains__ bug"""
import pytest
import sortedcontainers

def test_contains_basic():
    """Basic contains test - 3 should be in [1,2,3,4,5]"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5])
    assert 3 in sl, '3 should be in SortedList([1,2,3,4,5])'

def test_contains_two_lists():
    """Two lists in the sorted list structure"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert 5 in sl
    assert 10 in sl
    assert 1 in sl

def test_contains_after_remove():
    """Contains works after remove"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5])
    sl.remove(3)
    assert 3 not in sl
    assert 1 in sl

def test_contains_float():
    """Float values"""
    sl = sortedcontainers.SortedList([1.0, 2.5, 3.0])
    assert 2.5 in sl
    assert 2.6 not in sl

def test_contains_string():
    """String values"""
    sl = sortedcontainers.SortedList(['a', 'b', 'c'])
    assert 'b' in sl
    assert 'd' not in sl

def test_contains_large_value():
    """Large values"""
    sl = sortedcontainers.SortedList([1000000, 2000000, 3000000])
    assert 2000000 in sl
    assert 1000001 not in sl

def test_contains_negative():
    """Negative values"""
    sl = sortedcontainers.SortedList([-5, -2, 0, 3, 7])
    assert -2 in sl
    assert -1 not in sl

def test_contains_all_maxes():
    """Test when all lists have maxes"""
    sl = sortedcontainers.SortedList([1, 2, 3, 4, 5])
    for i in range(6, 100):
        sl.add(i)
    assert 50 in sl
    assert 100 in sl

def test_sortedset_contains_bug():
    """Test SortedSet.__contains__ bug - inverted logic"""
    ss = sortedcontainers.SortedSet([1, 2, 3, 4, 5])
    assert 3 in ss, '3 should be in SortedSet([1,2,3,4,5])'
    assert 6 not in ss, '6 should not be in SortedSet([1,2,3,4,5])'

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
