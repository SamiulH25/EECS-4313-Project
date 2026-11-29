from sortedcontainers import *
import random
from sortedcontainers import SortedList
from hypothesis import given, strategies as st
import pytest

def test_count_agrees_with_manual_count():
    """Test that count() agrees with manual iteration."""
    sl = SortedList([1, 2, 2, 3, 3, 3, 4])
    for val in set(sl):
        expected = sum((1 for x in sl if x == val))
        assert sl.count(val) == expected
