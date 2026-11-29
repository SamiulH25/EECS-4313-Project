"""Tests for SortedList.update, __contains__, discard, remove at risk points."""
from sortedcontainers import *
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

def test_discard_existing_value():
    """Test discard removes the value."""
    sl = SortedList([1, 2, 2, 3])
    sl.discard(2)
    assert len(sl) == 3
    assert list(sl) == [1, 2, 3]

@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=0, max_size=30))
def test_contains_vs_reference_model(data):
    """Differential test: contains should match reference model."""
    sl = SortedList()
    ref_set = set()
    for val in data:
        sl.add(val)
        ref_set.add(val)
    for val in data:
        expected = val in ref_set
        actual = val in sl
        assert actual == expected, f'Failed for {val}: expected {expected}, got {actual}'

@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=1, max_size=30))
def test_discard_vs_reference_model(data):
    """Differential test: discard should match reference model."""
    sl = SortedList()
    ref = []
    for val in data:
        sl.add(val)
        ref.append(val)
    discard_vals = data[:len(data) // 2]
    for val in discard_vals:
        sl.discard(val)
        if val in ref:
            ref.remove(val)
    assert list(sl) == sorted(ref)

def test_discard_twice_same_value():
    """Test discarding same value twice is safe."""
    sl = SortedList([1, 2, 3])
    sl.discard(2)
    sl.discard(2)
    assert list(sl) == [1, 3]

def test_remove_after_discard():
    """Test remove after discard works correctly."""
    sl = SortedList([1, 2, 2, 3])
    sl.discard(2)
    sl.remove(2)
    assert list(sl) == [1, 3]
