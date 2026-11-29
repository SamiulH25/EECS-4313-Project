"""Tests for SortedKeyList __contains__, discard, remove with focus on boundary cases."""
from sortedcontainers import *
from sortedcontainers import SortedKeyList
import hypothesis
from hypothesis import given, strategies as st

def test_contains_with_duplicates_and_key():
    """Test __contains__ with duplicate keys (L1938, L1941, L1944, L1946)."""
    skl = SortedKeyList([(1, 10), (1, 20), (2, 30), (1, 40)], key=lambda x: x[0])
    assert (1, 10) in skl
    assert (1, 20) in skl
    assert (1, 40) in skl
    assert (2, 30) in skl
    assert (1, 50) not in skl
    assert (3, 100) not in skl

def test_remove_with_duplicates_and_key():
    """Test remove with duplicate keys (L2039, L2040, L2042, L2046, L2048)."""
    skl = SortedKeyList([(1, 10), (1, 20), (2, 30), (1, 40)], key=lambda x: x[0])
    skl.remove((1, 20))
    assert (1, 20) not in skl
    assert (1, 10) in skl
    assert (1, 40) in skl
    skl.remove((1, 10))
    assert (1, 10) not in skl
    assert (1, 40) in skl
