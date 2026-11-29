from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_discard_key_function():
    """Test discard with a key function that transforms values."""

    def key(x):
        return x % 3
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], key=key)
    assert 5 in skl
    skl.discard(5)
    assert 5 not in skl, 'discard failed with key function'
