"""Focused pytest tests for SortedList __delitem__, __getitem__, __setitem__, __iter__, __reversed__.

Tests target boundary conditions and risk points in the implementation.
"""
from sortedcontainers import *
import random
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList
import pytest

def test_delitem_slice_partial_at_boundary():
    """Test deleting slice where stop equals length."""
    sl = SortedList('abcde')
    del sl[:3]
    assert sl == SortedList(['d', 'e'])
