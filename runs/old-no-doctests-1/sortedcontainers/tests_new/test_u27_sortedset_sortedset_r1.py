"""Tests for SortedSet union, update, __reduce__, __repr__, and _check."""
from sortedcontainers import *
from sortedcontainers import SortedSet
import pickle
import pytest
from hypothesis import given, settings, strategies as st

def test_update_threshold_below():
    """Test update when 4*len(values) <= len(_set), uses incremental add."""
    ss = SortedSet(range(10))
    ss.update([10, 11])
    assert len(ss) == 12
    assert 10 in ss
    assert 11 in ss

def test_update_threshold_at_boundary():
    """Test update when 4*len(values) == len(_set), should use rebuild."""
    ss = SortedSet(range(8))
    ss.update([8, 9, 10])
    assert len(ss) == 11
    assert 8 in ss
    assert 9 in ss
    assert 10 in ss
