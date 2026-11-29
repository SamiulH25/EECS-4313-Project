from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_discard_with_key():
    """Test discard with key function."""
    sl = SortedKeyList(key=lambda x: x % 3)
    sl.add(1)
    sl.add(4)
    sl.discard(1)
    assert 1 not in sl
    assert 4 in sl

def test_remove_with_key():
    """Test remove with key function."""
    sl = SortedKeyList(key=lambda x: x % 3)
    sl.add(1)
    sl.add(4)
    sl.remove(1)
    assert 1 not in sl
    assert 4 in sl
