from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestSortedListLenAndContains:

    def test_contains_duplicates(self):
        sl = SortedList([1, 2, 2, 3])
        assert 2 in sl
