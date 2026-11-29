from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_update_with_duplicates_fixed():
    """Test update with duplicates - fixed version."""
    sl = SortedKeyList([1, 3], key=lambda x: x)
    sl.update([1, 2, 2, 3])
    assert len(sl) == 5
    assert list(sl) == [1, 1, 2, 2, 3]

def test_init_with_key_function_duplicates_fixed():
    """Test init with key function and duplicates - fixed version."""
    sl = SortedKeyList([1, 2, 2, 3], key=lambda x: x % 2)
    assert len(sl) == 4
    assert list(sl) == [1, 2, 2, 3]

def test_bisect_key_left_with_key():
    """Test bisect_key_left with key function."""
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x * 2)
    assert sl.bisect_key_left(4) == 1
    assert sl.bisect_key_left(5) == 2
    assert sl.bisect_key_left(2) == 0
    assert sl.bisect_key_left(10) == 5
    assert sl.bisect_key_left(11) == 5
