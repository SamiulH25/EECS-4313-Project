"""Test cases for SortedList.update, __contains__, discard, remove focusing on risk points."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

def test_discard_exists_then_not():
    """Test discard removes existing value, then subsequent discard does nothing."""
    sl = SortedList([1, 2, 3])
    sl.discard(2)
    assert 2 not in sl
    sl.discard(2)
    assert len(sl) == 2

def test_duplicate_values_in_list():
    """Test operations work correctly with duplicate values."""
    sl = SortedList([1, 2, 2, 3, 4])
    assert 2 in sl
    assert sl.count(2) == 2
    sl.discard(2)
    assert sl.count(2) == 1
    assert list(sl) == [1, 2, 3, 4]
    sl.remove(2)
    assert 2 not in sl
    assert list(sl) == [1, 3, 4]

def test_update_with_duplicates():
    """Test update handles duplicates correctly."""
    sl = SortedList()
    sl.update([3, 1, 2, 1, 3])
    assert list(sl) == [1, 1, 2, 3, 3]
    assert sl.count(1) == 2
    assert sl.count(3) == 2

@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=30))
def test_contains_random_vs_reference(data):
    """Differential test: compare __contains__ against reference implementation."""
    sl = SortedList(sorted(set(data)))
    ref_set = set(data)
    for item in data + [-1, 101]:
        expected = item in ref_set
        actual = item in sl
        assert actual == expected, f'Contains mismatch for {item}: {actual} != {expected}'

@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=30))
def test_discard_random_vs_reference(data):
    """Differential test: compare discard against reference implementation."""
    sl = SortedList(sorted(set(data)))
    ref_list = list(sorted(set(data)))
    for item in data[:10]:
        if item in ref_list:
            sl.discard(item)
            ref_list.remove(item)
    assert list(sl) == ref_list, f'Discard mismatch: {list(sl)} != {ref_list}'
