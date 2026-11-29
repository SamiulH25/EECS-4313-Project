from sortedcontainers import *
from sortedcontainers import SortedSet
import pytest
import random
from hypothesis import given, strategies as st

def negate(value):
    return -value

def modulo(value):
    return value % 10

class ReferenceSortedSet:

    def __init__(self, iterable=None, key=None):
        self._list = []
        self._key_func = key
        if iterable is not None:
            for item in iterable:
                self._add(item)

    @property
    def key(self):
        return self._key_func

    def _add(self, value):
        self._list.append(value)
        self._list.sort(key=self._key_func if self._key_func else None)

    def __contains__(self, value):
        return value in self._list

    def __getitem__(self, index):
        return self._list[index]

    def __delitem__(self, index):
        del self._list[index]

    def __iter__(self):
        return iter(self._list)

    def __len__(self):
        return len(self._list)

    def clear(self):
        self._list.clear()

    def add(self, value):
        self._add(value)

    def update(self, *iterables):
        for iterable in iterables:
            for item in iterable:
                self._add(item)

    def pop(self, index=-1):
        return self._list.pop(index)

    def remove(self, value):
        self._list.remove(value)

    def copy(self):
        ref = ReferenceSortedSet()
        for item in self:
            ref._add(item)
        return ref

@given(st.lists(st.integers(-10, 10), min_size=0, max_size=20))
def test_contains_with_integers(values):
    """Test __contains__ with various integer values."""
    ss = SortedSet(values)
    for v in values:
        assert v in ss, f'{v} should be in set'
        ss.remove(v)
        assert v not in ss, f'{v} should not be in set after removal'
        ss.add(v)
        assert v in ss, f'{v} should be in set after re-add'

def test_contains_basic():
    """Basic __contains__ test from documentation."""
    ss = SortedSet([1, 2, 3, 4, 5])
    assert 3 in ss, '3 should be in set'
    assert 10 not in ss, '10 should not be in set'

def test_contains_empty():
    """__contains__ with empty set."""
    ss = SortedSet()
    assert 1 not in ss, '1 should not be in empty set'
    assert 0 not in ss, '0 should not be in empty set'

def test_contains_after_add():
    """__contains__ after adding elements."""
    ss = SortedSet()
    assert 1 not in ss
    ss.add(1)
    assert 1 in ss, '1 should be in set after add'
    ss.add(1)
    assert 1 in ss, '1 should still be in set'

@given(st.lists(st.text(), min_size=0, max_size=10))
def test_contains_with_strings(values):
    """Test __contains__ with string values."""
    ss = SortedSet(values)
    for v in values:
        assert v in ss, f'{v!r} should be in set'

@given(st.lists(st.text(), min_size=0, max_size=10))
def test_contains_agrees_with_list_conversion(values):
    """Test that __contains__ agrees with list(c)."""
    ss = SortedSet(values)
    for v in values:
        in_set = v in ss
        in_list = v in list(ss)
        assert in_set == in_list, f'__contains__ disagrees with list conversion for {v!r}'

def test_remove_basic():
    """Test remove method."""
    ss = SortedSet([1, 2, 3])
    ss.remove(2)
    assert 2 not in ss
    assert list(ss) == [1, 3]

def test_copy():
    """Test copy method."""
    ss = SortedSet([1, 2, 3])
    ss_copy = ss.copy()
    assert list(ss_copy) == [1, 2, 3]
    ss_copy.add(4)
    assert 4 not in ss

def test_differential_contains():
    """Differential test for __contains__."""
    for size in range(0, 30):
        values = list(range(size))
        random.shuffle(values)
        ss = SortedSet(values)
        ref = ReferenceSortedSet(values)
        for v in values:
            assert (v in ss) == (v in ref)
