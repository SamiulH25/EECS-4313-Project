import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def test_copy_preserves_order_and_values():
    """copy creates a new list with same values in same order."""
    skl = SortedKeyList([3, 1, 2], key=lambda x: -x)
    copy_skl = skl.copy()
    assert list(copy_skl) == [3, 1, 2]
    assert copy_skl.key == skl.key
    assert len(copy_skl) == len(skl)
