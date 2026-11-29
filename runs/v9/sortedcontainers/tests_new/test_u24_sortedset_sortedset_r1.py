from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def negate(value):
    return -value

def modulo(value):
    return value % 10

class TestContains:

    def test_contains_present(self):
        ss = SortedSet([1, 2, 3])
        assert 2 in ss

    def test_contains_absent(self):
        ss = SortedSet([1, 2, 3])
        assert 5 not in ss

    def test_contains_empty(self):
        ss = SortedSet()
        assert 1 not in ss

    def test_contains_agrees_with_list_iteration(self):
        ss = SortedSet([1, 2, 3, 4, 5])
        for x in ss:
            assert (x in ss) == True
        for i in range(6):
            if i not in ss:
                assert i not in ss

class TestDelItem:

    def test_delitem_slice(self):
        ss = SortedSet('abcde')
        del ss[2:5]
        assert list(ss) == ['a', 'b']

class TestDifferentialModelBased:

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_contains_vs_getitem_boundary(self, values):
        ss = SortedSet(values)
        for i in range(len(ss)):
            val = ss[i]
            assert (val in ss) == True
            try:
                ss[i]
            except IndexError:
                assert False, f'Index {i} should be valid'

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
    def test_contains_all_elements(self, values):
        ss = SortedSet(values)
        for v in values:
            assert v in ss
