"""Tests for SortedList.update, __contains__, discard, remove."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st
import random

def ref_contains(lst, value):
    return value in lst

def ref_discard(lst, value):
    if value in lst:
        lst.remove(value)

def ref_remove(lst, value):
    if value not in lst:
        raise ValueError(f'{value!r} not in list')
    lst.remove(value)

def ref_update(lst, iterable):
    lst.extend(sorted(iterable))

def ref_count(lst, value):
    return lst.count(value)

def ref_index(lst, value):
    try:
        return lst.index(value)
    except ValueError:
        raise

class TestContains:

    def test_contains_basic(self):
        """Basic contains test."""
        sl = SortedList([1, 2, 3, 4, 5])
        assert 3 in sl
        assert 10 not in sl

    def test_contains_boundary_first(self):
        """Contains at first element."""
        sl = SortedList([1, 2, 3])
        assert 1 in sl
        assert sl[0] == 1

    def test_contains_boundary_last(self):
        """Contains at last element."""
        sl = SortedList([1, 2, 3])
        assert 3 in sl
        assert sl[-1] == 3

    def test_contains_boundary_middle(self):
        """Contains at middle element."""
        sl = SortedList([1, 2, 3, 4, 5])
        assert 3 in sl
        assert sl[2] == 3

    def test_contains_agrees_with_getitem(self):
        """Contains should agree with getitem."""
        sl = SortedList([1, 3, 5, 7, 9])
        for i in range(len(sl)):
            val = sl[i]
            assert val in sl
        for val in sl:
            assert val in sl

class TestDiscard:

    def test_discard_basic(self):
        """Basic discard test."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert list(sl) == [1, 2, 4, 5]

    def test_discard_first(self):
        """Discard first element."""
        sl = SortedList([1, 2, 3])
        sl.discard(1)
        assert list(sl) == [2, 3]

    def test_discard_last(self):
        """Discard last element."""
        sl = SortedList([1, 2, 3])
        sl.discard(3)
        assert list(sl) == [1, 2]

    def test_discard_middle(self):
        """Discard middle element."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert list(sl) == [1, 2, 4, 5]

    def test_discard_agrees_with_remove_if_exists(self):
        """Discard should behave like remove when value exists."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        ref = [1, 2, 3, 4, 5][:]
        ref_discard(ref, 3)
        assert list(sl) == ref

class TestRemove:

    def test_remove_agrees_with_discard_when_exists(self):
        """Remove should behave like discard when value exists, but raise when not."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl1 = SortedList([1, 2, 3, 4, 5])
        sl1.remove(3)
        sl2 = SortedList([1, 2, 3, 4, 5])
        sl2.discard(3)
        assert list(sl1) == list(sl2)
        with pytest.raises(ValueError):
            sl1.remove(10)
        sl1.discard(10)

class TestDifferential:

    @given(st.lists(st.integers(min_value=-100, max_value=100), max_size=20))
    def test_discard_differential(self, values):
        """Discard should match reference implementation."""
        sl = SortedList(values)
        ref = sorted(values)
        for v in values:
            sl.discard(v)
            ref_discard(ref, v)
        assert list(sl) == ref

    @given(st.lists(st.integers(min_value=-100, max_value=100), max_size=30))
    def test_remove_exception_differential(self, values):
        """Remove should raise when value not in list."""
        sl = SortedList(values)
        for v in range(-100, 101):
            if v not in sl:
                with pytest.raises(ValueError):
                    sl.remove(v)

class TestCrossMethod:

    def test_index_after_discard(self):
        """Index should work after discard."""
        sl = SortedList([1, 2, 3, 4, 5])
        sl.discard(3)
        assert sl.index(4) == 2

    def test_update_then_contains(self):
        """Contains should work after update."""
        sl = SortedList([1, 2, 3])
        sl.update([4, 5])
        assert 4 in sl
        assert 5 in sl
