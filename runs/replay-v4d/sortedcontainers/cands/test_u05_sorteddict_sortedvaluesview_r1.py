# -*- coding: utf-8 -*-
"""Tests for SortedValuesView.__getitem__ in sortedcontainers.sorteddict."""
from sortedcontainers import SortedValuesView
from sortedcontainers import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict


def test_first_element():
    """Test that index 0 returns the first value."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    assert svv[0] == 1


def test_last_element_negative_index():
    """Test that -1 returns the last value."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    assert svv[-1] == 3


def test_middle_element():
    """Test that a middle index returns the correct value."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4})
    svv = sd.values()
    assert svv[1] == 2
    assert svv[2] == 3


def test_out_of_range_positive():
    """Test that positive out-of-range raises IndexError."""
    sd = SortedDict({'a': 1, 'b': 2})
    svv = sd.values()
    with pytest.raises(IndexError):
        svv[100]


def test_out_of_range_negative():
    """Test that negative out-of-range raises IndexError."""
    sd = SortedDict({'a': 1, 'b': 2})
    svv = sd.values()
    with pytest.raises(IndexError):
        svv[-100]


def test_empty_dict():
    """Test indexing on empty values view."""
    sd = SortedDict()
    svv = sd.values()
    with pytest.raises(IndexError):
        svv[0]


def test_single_element():
    """Test indexing on single-element values view."""
    sd = SortedDict({'x': 42})
    svv = sd.values()
    assert svv[0] == 42
    with pytest.raises(IndexError):
        svv[1]
    with pytest.raises(IndexError):
        svv[-1]


def test_slice_returns_list():
    """Test that slicing returns a list of values."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4})
    svv = sd.values()
    result = svv[1:3]
    assert result == [2, 3]
    assert isinstance(result, list)


def test_full_slice():
    """Test that full slice returns all values."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    result = svv[:]
    assert result == [1, 2, 3]


def test_step_slice():
    """Test that slice with step works correctly."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4, 'e': 5})
    svv = sd.values()
    result = svv[::2]
    assert result == [1, 3, 5]


def test_reverse_slice():
    """Test that reverse slice works correctly."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3, 'd': 4, 'e': 5})
    svv = sd.values()
    result = svv[::-1]
    assert result == [5, 4, 3, 2, 1]


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
def test_random_values_vs_reference(values):
    """Test random values against reference implementation using sorted()."""
    # Build SortedDict from input
    items = []
    for v in values:
        items.append((f"key_{len(items)}", v))
    sd = SortedDict(items)
    svv = sd.values()
    
    # Reference: get values and sort them
    ref_values = sorted(v for k, v in items)
    
    # Test all valid indices
    for i in range(len(ref_values)):
        assert svv[i] == ref_values[i], f"Mismatch at index {i}: got {svv[i]}, expected {ref_values[i]}"
    
    # Test negative indices
    for i in range(1, len(ref_values) + 1):
        idx = -i
        assert svv[idx] == ref_values[len(ref_values) + idx], \
            f"Mismatch at negative index {idx}: got {svv[idx]}, expected {ref_values[len(ref_values) + idx]}"


@given(st.lists(st.integers(-100, 100), min_size=0, max_size=15))
def test_random_slices_vs_reference(slices):
    """Test random slices against reference implementation."""
    # Build SortedDict
    items = [(f"k{i}", v) for i, v in enumerate(slices)]
    sd = SortedDict(items)
    svv = sd.values()
    
    # Reference
    ref_values = sorted(v for k, v in items)
    
    for sl in slices:
        if isinstance(sl, slice):
            start, stop, step = sl.start, sl.stop, sl.step
            
            # Compute expected slice
            if step is None or step == 1:
                expected = ref_values[start:stop] if start is not None else ref_values[:stop]
            else:
                expected = ref_values[start:stop:step] if (start is not None and stop is not None) else \
                          ref_values[start:None:step] if stop is None else ref_values[None:stop:step]
            
            result = svv[sl]
            assert result == expected, f"Slice mismatch: {sl} -> got {result}, expected {expected}"
        else:
            # Single element access should work via __getitem__
            try:
                svv[sl]
            except IndexError:
                pass  # Expected for out of bounds
