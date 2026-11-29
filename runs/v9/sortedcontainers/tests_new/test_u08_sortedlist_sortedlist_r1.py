"""Tests for SortedList.update, __contains__, discard, remove with focus on boundary conditions."""
from sortedcontainers import *
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList

def test_contains_at_end_boundary():
    """Test __contains__ when value equals the last max."""
    sl = SortedList([1, 2, 3, 4, 5])
    assert 5 in sl
    assert sl.__contains__(5) is True
    assert 6 not in sl
    assert sl.__contains__(6) is False

def test_discard_existing_value():
    """Test discard removes existing value."""
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(3)
    assert 3 not in sl
    assert len(sl) == 4
    assert list(sl) == [1, 2, 4, 5]
