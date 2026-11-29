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

    def test_eviction_removes_lowest_frequency_item(self):
        """Test that eviction correctly removes least frequently used items."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['a']
        cache['a']
        cache['d'] = 4
        assert 'a' in cache
        assert 'd' in cache
        assert 'b' not in cache or 'c' not in cache

    def test_full_capacity_with_access_pattern(self):
        """Test eviction pattern when filling cache with various accesses."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        for _ in range(10):
            _ = cache['a']
        cache['d'] = 4
        cache['e'] = 5
        assert 'a' in cache
        assert 'd' in cache
        assert 'e' in cache
        assert len(cache) == 3
