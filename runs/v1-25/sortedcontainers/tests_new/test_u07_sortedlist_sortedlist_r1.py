from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

class TestSortedListInit:

    def test_init_key_assertion(self):
        with pytest.raises(AssertionError):
            SortedList([1, 2], key=lambda x: x)

class TestSortedListGetItemSetItem:

    def test_setitem_raises(self):
        sl = SortedList([1, 2, 3])
        with pytest.raises(TypeError):
            sl[0] = 5

class TestSortedListBisect:

    def test_bisect_right(self):
        sl = SortedList([1, 3, 5, 7, 9])
        assert sl.bisect_right(3) == 2
        assert sl.bisect_right(4) == 3
        assert sl.bisect_right(0) == 0
        assert sl.bisect_right(10) == 5

class TestSortedListLenAndContains:

    def test_contains(self):
        sl = SortedList([1, 2, 3])
        assert 2 in sl
        assert 4 not in sl

    def test_contains_duplicates(self):
        sl = SortedList([1, 2, 2, 3])
        assert 2 in sl
