from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUCacheRiskPoints:
    """Tests targeting specific risk points in LFU cache implementation."""

    def test_setitem_initial_count_is_one(self):
        """L186: __setitem__ should initialize counter to 1, not -1 or 0."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1

    def test_getitem_increases_counter(self):
        """L181: __getitem__ should increment counter on access."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1
        cache['a']
        assert cache._LFUCache__counter['a'] == 2
        cache['a']
        assert cache._LFUCache__counter['a'] == 3
