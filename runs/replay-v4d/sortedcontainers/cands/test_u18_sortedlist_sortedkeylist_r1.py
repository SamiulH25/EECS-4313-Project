from sortedcontainers import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList


def test_contains_empty():
    skl = SortedKeyList()
    assert 5 not in skl


def test_contains_not_present():
    skl = SortedKeyList([1, 2, 3])
    assert 5 not in skl


def test_contains_single_element():
    skl = SortedKeyList([1])
    assert 1 in skl


def test_contains_all_elements():
    skl = SortedKeyList([1, 2, 3, 4, 5])
    for i in range(1, 6):
        assert i in skl


def test_discard_not_present_no_error():
    skl = SortedKeyList([1, 2, 3])
    skl.discard(99)
    assert list(skl) == [1, 2, 3]


def test_discard_removes_element():
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl.discard(3)
    assert list(skl) == [1, 2, 4, 5]


def test_remove_not_present_raises():
    skl = SortedKeyList([1, 2, 3])
    with pytest.raises(ValueError):
        skl.remove(99)


def test_remove_removes_element():
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl.remove(3)
    assert list(skl) == [1, 2, 4, 5]


def test_remove_preserves_order():
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl.remove(1)
    assert list(skl) == [2, 3, 4, 5]


def test_remove_from_middle():
    skl = SortedKeyList([1, 2, 3, 4, 5])
    skl.remove(3)
    assert list(skl) == [1, 2, 4, 5]


@given(st.lists(st.integers(), max_size=20))
def test_contains_discard_remove_consistency(data):
    ref = set(data)
    skl = SortedKeyList(data)
    for val in data:
        assert val in skl
        skl.discard(val)
        assert val not in skl


@given(st.lists(st.integers(), max_size=20))
def test_remove_discard_difference(data):
    ref = set(data)
    skl = SortedKeyList(data)
    for val in data:
        if val in skl:
            skl.remove(val)
        else:
            skl.discard(val)
        assert val not in skl


@given(st.lists(st.integers(), max_size=10))
def test_remove_with_duplicates(data):
    ref = []
    skl = SortedKeyList(data)
    for val in data:
        ref.append(val)
    expected_count = ref.count(ref[0]) if ref else 0
    assert len(list(skl)) == len(ref)
    for val in data:
        if ref.count(val) > 0:
            skl.remove(val)
            ref.pop(ref.index(val))
    assert len(list(skl)) == 0


def test_remove_last_element():
    skl = SortedKeyList([1, 2, 3])
    skl.remove(3)
    assert list(skl) == [1, 2]


def test_remove_first_element():
    skl = SortedKeyList([1, 2, 3])
    skl.remove(1)
    assert list(skl) == [2, 3]


def test_remove_second_element():
    skl = SortedKeyList([1, 2, 3])
    skl.remove(2)
    assert list(skl) == [1, 3]


def test_discard_last_element():
    skl = SortedKeyList([1, 2, 3])
    skl.discard(3)
    assert list(skl) == [1, 2]


def test_discard_first_element():
    skl = SortedKeyList([1, 2, 3])
    skl.discard(1)
    assert list(skl) == [2, 3]


def test_discard_second_element():
    skl = SortedKeyList([1, 2, 3])
    skl.discard(2)
    assert list(skl) == [1, 3]


@given(st.lists(st.integers(), max_size=30))
def test_remove_multiple_times(data):
    ref = []
    skl = SortedKeyList(data)
    for val in data:
        ref.append(val)
    while len(ref) > 0:
        val = ref.pop(0)
        try:
            skl.remove(val)
        except ValueError:
            pass
    assert len(list(skl)) == 0


@given(st.lists(st.integers(), max_size=30))
def test_discard_multiple_times(data):
    ref = set(data)
    skl = SortedKeyList(data)
    for val in data:
        if val in ref:
            ref.discard(val)
    assert len(list(skl)) == 0


def test_remove_with_key_function():
    from operator import neg
    skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
    skl.remove(3)
    assert list(skl) == [5, 4, 2, 1]


def test_discard_with_key_function():
    from operator import neg
    skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
    skl.discard(3)
    assert list(skl) == [5, 4, 2, 1]


def test_remove_nonexistent_with_key_function():
    from operator import neg
    skl = SortedKeyList([1, 2, 3], key=neg)
    with pytest.raises(ValueError):
        skl.remove(99)


def test_discard_nonexistent_with_key_function():
    from operator import neg
    skl = SortedKeyList([1, 2, 3], key=neg)
    skl.discard(99)
    assert list(skl) == [1, 2, 3]


@given(st.lists(st.integers(), max_size=15))
def test_contains_after_remove(data):
    ref = set(data)
    skl = SortedKeyList(data)
    for val in data:
        if val in ref:
            ref.discard(val)
            skl.remove(val)
        assert val not in skl
    # Check remaining elements are still in list
    for val in data:
        if val in ref:
            assert val in skl


@given(st.lists(st.integers(), max_size=15))
def test_discard_then_contains(data):
    ref = set(data)
    skl = SortedKeyList(data)
    for val in data:
        if val in ref:
            ref.discard(val)
            skl.discard(val)
        assert val not in skl
    # Check remaining elements are still in list
    for val in data:
        if val in ref:
            assert val in skl
