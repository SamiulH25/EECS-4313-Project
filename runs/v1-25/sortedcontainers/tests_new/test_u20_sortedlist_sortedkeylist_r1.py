import pytest
from sortedcontainers import SortedKeyList, SortedList
from hypothesis import given, strategies as st
from operator import neg

def test_bisect_key_left_with_duplicates():
    """Test bisect_key_left places insertion point before duplicates."""
    skl = SortedKeyList([1, 2, 2, 2, 3], key=lambda x: x)
    idx = skl.bisect_key_left(2)
    assert idx == 1
    skl.insert(idx, 0)
    result = list(skl)
    assert result == [0, 1, 2, 2, 2, 3]

def test_bisect_key_right_with_duplicates():
    """Test bisect_key_right places insertion point after duplicates."""
    skl = SortedKeyList([1, 2, 2, 2, 3], key=lambda x: x)
    idx = skl.bisect_key_right(2)
    assert idx == 4
    skl.insert(idx, 4)
    result = list(skl)
    assert result == [1, 2, 2, 2, 4, 3]
