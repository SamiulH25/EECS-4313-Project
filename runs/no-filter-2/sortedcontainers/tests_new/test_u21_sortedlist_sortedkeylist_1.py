from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_count_all_same():
    """Test count when all elements have same key."""
    sl = SortedKeyList([1, 2, 3], key=lambda x: x % 2)
    assert sl.count(1) == 3

def test_count_with_key_function():
    """Test count with key function."""
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x % 3)
    assert sl.count(1) == 2
    assert sl.count(2) == 2
    assert sl.count(0) == 1

def test_count_with_complex_key():
    """Test count with complex key function."""
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x * x)
    assert sl.count(1) == 1
    assert sl.count(4) == 1
    assert sl.count(9) == 1
    assert sl.count(16) == 1
    assert sl.count(25) == 1

def test_count_preserves_order():
    """Test count doesn't change list order."""
    sl = SortedKeyList([1, 2, 3, 2, 1], key=lambda x: x)
    sl.count(2)
    assert list(sl) == [1, 2, 2, 3]
