import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUCacheRiskPoints:
    """Tests targeting specific risk points in LFU cache implementation."""

    def test_getitem_increases_counter(self):
        """L181: __getitem__ should increment counter on access."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1
        cache['a']
        assert cache._LFUCache__counter['a'] == 2
        cache['a']
        assert cache._LFUCache__counter['a'] == 3
