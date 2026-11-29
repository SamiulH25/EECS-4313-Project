from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_bisect_key_left():
    """Test bisect_key_left with key function."""
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x * 2)
    assert sl.bisect_key_left(4) == 1
    assert sl.bisect_key_left(5) == 2
    assert sl.bisect_key_left(2) == 0
    assert sl.bisect_key_left(10) == 5
    assert sl.bisect_key_left(11) == 5

def test_irange_key():
    """Test irange_key with key function."""
    sl = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: x * 2)
    result = list(sl.irange_key(4, 8))
    assert result == [2, 3, 4], f'Expected [2, 3, 4], got {result}'
    result = list(sl.irange_key(10, 12))
    assert result == [], f'Expected [], got {result}'
