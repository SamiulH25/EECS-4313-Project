import random
from operator import neg, itemgetter
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def test_update_with_duplicate_values():
    """Test update handles duplicate values correctly."""
    skl = SortedKeyList([1, 2, 3])
    skl.update([2, 2, 4])
    assert list(skl) == [1, 2, 2, 3, 4]
    assert skl.count(2) == 2
