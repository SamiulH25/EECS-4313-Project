from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_discard_with_duplicate_keys():
    """Test discard when multiple values have the same key."""
    skl = SortedKeyList([2, 4, 1, 3, 6, 8], key=lambda x: x % 2)
    assert len(skl) == 6
    skl.discard(2)
    assert 2 not in skl
    assert 4 in skl
    assert 6 in skl
    assert 8 in skl

def test_discard_last_in_sublist():
    """Test discard when value is at the end of a sublist."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6], key=lambda x: x % 3)
    assert len(skl) == 6
    skl.discard(6)
    assert 6 not in skl
    assert len(skl) == 5

def test_discard_with_idx_plus_2_bug():
    """Test that discard properly handles duplicate keys."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8], key=lambda x: x % 4)
    assert len(skl) == 8
    skl.discard(5)
    assert 5 not in skl
    assert 1 in skl
    assert len(skl) == 7
