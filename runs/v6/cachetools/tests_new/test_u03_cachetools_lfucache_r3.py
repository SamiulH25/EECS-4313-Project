"""Tests for LFUCache focusing on risk points not yet covered."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUCacheRiskPoints:
    """Tests targeting specific risk points in LFUCache implementation."""

    def test_popitem_returns_least_frequent(self):
        """L195: popitem should return the least frequently used item."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['b']
        cache['b']
        key1, val1 = cache.popitem()
        assert key1 == 'a', f"Expected 'a', got '{key1}'"
        key2, val2 = cache.popitem()
        assert key2 == 'c', f"Expected 'c', got '{key2}'"
        key3, val3 = cache.popitem()
        assert key3 == 'b', f"Expected 'b', got '{key3}'"
