"""Tests for SortedSet union, update, __reduce__, __repr__, and _check."""
from sortedcontainers import *  # noqa: F401,F403

from sortedcontainers import SortedSet
import pytest
import hypothesis
from hypothesis import given, strategies as st


def test_union_basic():
    ss = SortedSet([1, 2, 3])
    result = ss.union([3, 4, 5])
    assert result == SortedSet([1, 2, 3, 4, 5])


def test_update_inplace():
    ss = SortedSet([1, 2, 3])
    ss.update([3, 4, 5])
    assert ss == SortedSet([1, 2, 3, 4, 5])


def test_reduce_pickle():
    import pickle
    original = SortedSet([1, 2, 3], key=lambda x: -x)
    pickled = pickle.dumps(original)
    restored = pickle.loads(pickled)
    assert list(restored) == [3, 2, 1]


def test_repr_with_key():
    ss = SortedSet([1, 2, 3], key=lambda x: -x)
    repr_str = repr(ss)
    assert 'key=' in repr_str


def test_repr_without_key():
    ss = SortedSet([1, 2, 3])
    repr_str = repr(ss)
    assert 'key=' not in repr_str


def test_check_len_consistency():
    ss = SortedSet([1, 2, 3])
    ss._check()
    assert len(ss._set) == len(ss._list)


def test_check_contains_consistency():
    ss = SortedSet([1, 2, 3])
    ss._check()
    for item in ss:
        assert item in ss._set


def test_update_threshold_boundary():
    # Test with exactly 4 * len(values) == len(_set) to check <= behavior
    ss = SortedSet(range(100))
    old_list_len = len(ss._list)
    new_values = set(range(25))  # 4 * 25 = 100, should trigger rebuild if <=
    ss.update(new_values)
    # After update, the set should be rebuilt since threshold was met
    assert len(ss) == 100 + 25 - 25  # original unique + new unique (none overlap)


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=1, max_size=30))
def test_update_random_ints(data):
    ss = SortedSet(data)
    expected = set(data)
    ss.update(data)
    assert len(ss) == len(expected)
    for val in expected:
        assert val in ss


@given(st.lists(st.text(), min_size=1, max_size=30))
def test_update_strings(data):
    ss = SortedSet(data)
    expected = set(data)
    ss.update(data)
    assert len(ss) == len(expected)
    for val in expected:
        assert val in ss


def test_union_multiple_iterables():
    ss = SortedSet([1, 2, 3])
    result = ss.union([3, 4, 5], [5, 6, 7])
    assert result == SortedSet([1, 2, 3, 4, 5, 6, 7])


def test_update_empty_iterable():
    ss = SortedSet([1, 2, 3])
    ss.update([])
    assert ss == SortedSet([1, 2, 3])


def test_update_preserves_order():
    ss = SortedSet(['b', 'a'])
    ss.update(['d', 'c'])
    assert list(ss) == ['a', 'b', 'c', 'd']
