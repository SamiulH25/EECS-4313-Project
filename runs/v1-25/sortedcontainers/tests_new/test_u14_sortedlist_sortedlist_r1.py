"""Tests for SortedList.count, copy, append, extend, insert, pop."""
from sortedcontainers import SortedList
import pytest
from hypothesis import given, strategies as st

def test_pop_positive_index():
    """Test pop with positive index."""
    sl = SortedList('abcde')
    assert sl.pop(0) == 'a'
    assert sl.pop(1) == 'b'
    assert sl.pop(2) == 'd'

@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=20))
def test_pop_vs_reference_random(data):
    """Differential test: pop behavior matches reference list."""
    sl = SortedList(data)
    ref = sorted(data)
    while sl:
        idx = len(ref) - 1 if ref else -1
        sl_val = sl.pop(idx)
        ref_val = ref[idx]
        assert sl_val == ref_val

@given(st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=50))
def test_pop_order_matches_reference(numbers):
    """Test that popping in order produces same sequence as reference."""
    sl = SortedList(numbers)
    ref = sorted(numbers)
    result = []
    while sl:
        sl_val = sl.pop()
        ref_val = ref[-1]
        assert sl_val == ref_val
        result.append(sl_val)
    assert result == ref[::-1]
