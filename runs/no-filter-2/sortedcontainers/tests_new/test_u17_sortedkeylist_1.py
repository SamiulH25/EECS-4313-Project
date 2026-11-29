from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_init_with_key_function_duplicates():
    """Test SortedKeyList with key function and duplicates."""
    sl = SortedKeyList([1, 2, 2, 3], key=lambda x: x % 2)
    assert list(sl) == [1, 2, 2, 3]

def test_update_with_duplicates():
    """Test update with duplicates."""
    sl = SortedKeyList([1, 3], key=lambda x: x)
    sl.update([1, 2, 2, 3])
    assert list(sl) == [1, 1, 2, 2, 3]
