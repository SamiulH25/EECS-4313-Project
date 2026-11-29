"""Tests for SortedKeysView._from_iterable and __getitem__."""
from sortedcontainers import SortedKeysView
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict, SortedKeysView


def get_keysview(d):
    return d.keys()


class TestFromIterable:
    """Tests for SortedKeysView._from_iterable classmethod."""

    def test_from_iterable_empty(self):
        skv = SortedKeysView._from_iterable([])
        assert len(skv) == 0
        assert list(skv) == []

    def test_from_iterable_single(self):
        skv = SortedKeysView._from_iterable([5])
        assert len(skv) == 1
        assert list(skv) == [5]

    def test_from_iterable_unsorted(self):
        skv = SortedKeysView._from_iterable([3, 1, 4, 1, 5, 9, 2, 6])
        expected = sorted([3, 1, 4, 1, 5, 9, 2, 6])
        assert list(skv) == expected

    def test_from_iterable_strings(self):
        skv = SortedKeysView._from_iterable(['z', 'a', 'm'])
        assert list(skv) == ['a', 'm', 'z']

    def test_from_iterable_mixed_types(self):
        # Strings sort before integers in Python's default ordering
        skv = SortedKeysView._from_iterable([1, 'a', 2, 'b'])
        expected = sorted([1, 'a', 2, 'b'])
        assert list(skv) == expected

    def test_from_iterable_with_duplicates(self):
        skv = SortedKeysView._from_iterable([1, 1, 2, 2, 2])
        assert len(skv) == 5
        assert list(skv) == [1, 1, 2, 2, 2]


class TestGetItem:
    """Tests for SortedKeysView.__getitem__ method."""

    def test_getitem_first_element(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
        skv = sd.keys()
        assert skv[0] == 'a'

    def test_getitem_middle_element(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
        skv = sd.keys()
        assert skv[1] == 'b'

    def test_getitem_last_element(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
        skv = skv  # keys view is sorted
        assert skv[-1] == 'c'

    def test_getitem_negative_index(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
        skv = sd.keys()
        assert skv[-1] == 'c'
        assert skv[-2] == 'b'
        assert skv[-3] == 'a'

    def test_getitem_slice_all(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
        skv = sd.keys()
        result = skv[:]
        assert result == ['a', 'b', 'c']

    def test_getitem_slice_partial(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4})
        skv = sd.keys()
        result = skv[1:3]
        assert result == ['b', 'c']

    def test_getitem_slice_with_step(self):
        sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4, 'e': 5})
        skv = sd.keys()
        result = skv[::2]
        assert result == ['a', 'c', 'e']

    def test_getitem_out_of_range_positive(self):
        sd = SortedDict({'a': 1, 'b': 2})
        skv = sd.keys()
        with pytest.raises(IndexError):
            skv[100]

    def test_getitem_out_of_range_negative(self):
        sd = SortedDict({'a': 1, 'b': 2})
        skv = sd.keys()
        with pytest.raises(IndexError):
            skv[-100]

    def test_getitem_empty_view(self):
        sd = SortedDict()
        skv = sd.keys()
        with pytest.raises(IndexError):
            skv[0]

    def test_getitem_single_element(self):
        sd = SortedDict({'x': 1})
        skv = sd.keys()
        assert skv[0] == 'x'
        assert skv[-1] == 'x'


@given(st.lists(st.integers(-100, 100), max_size=30))
def test_getitem_consistency_random_ints(data):
    """Test that __getitem__ returns same values as direct list indexing on sorted data."""
    if not data:
        sd = SortedDict()
        skv = sd.keys()
        assert len(list(skv)) == 0
        return
    
    sd = SortedDict([(k, k) for k in range(len(data))])
    sd.update({i: i for i in data})
    skv = sd.keys()
    
    sorted_data = sorted(data)
    
    for i in range(len(sorted_data)):
        assert skv[i] == sorted_data[i], f"Index {i}: got {skv[i]}, expected {sorted_data[i]}"
    
    for i in range(-len(sorted_data), 0):
        assert skv[i] == sorted_data[i], f"Negative index {i}: got {skv[i]}, expected {sorted_data[i]}"


@given(st.lists(st.text(), max_size=30))
def test_getitem_consistency_random_strings(strings):
    """Test that __getitem__ returns same values as direct list indexing on sorted strings."""
    if not strings:
        sd = SortedDict()
        skv = sd.keys()
        assert len(list(skv)) == 0
        return
    
    sd = SortedDict([(k, k) for k in strings])
    skv = sd.keys()
    
    sorted_strings = sorted(strings)
    
    for i in range(len(sorted_strings)):
        assert skv[i] == sorted_strings[i], f"Index {i}: got {repr(skv[i])}, expected {repr(sorted_strings[i])}"
    
    for i in range(-len(sorted_strings), 0):
        assert skv[i] == sorted_strings[i], f"Negative index {i}: got {repr(skv[i])}, expected {repr(sorted_strings[i])}"
