"""Tests for SortedKeyList __contains__, discard, remove targeting unexercised branches."""
from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def test_contains_with_large_dataset():
    """Test __contains__ with a large dataset spanning many sublists."""
    n = 5000
    data = list(range(n))
    skl = SortedKeyList(data, key=lambda x: x // 100)
    test_values = [0, 1, 500, 1000, n - 1]
    for val in test_values:
        if val < n:
            assert val in skl
        else:
            assert val not in skl
