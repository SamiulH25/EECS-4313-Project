"""Tests for LFUCache focusing on untested risk points and coverage gaps."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter

class TestLFUCacheRiskPoints:
    """Target specific risk points in LFUCache implementation."""

    def test_frequent_items_evicted_last(self):
        """Items accessed more frequently should stay longer."""
        from cachetools import LFUCache
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        for _ in range(10):
            _ = cache['a']
        cache['d'] = 4
        assert 'a' in cache
        assert 'b' not in cache or 'c' not in cache
