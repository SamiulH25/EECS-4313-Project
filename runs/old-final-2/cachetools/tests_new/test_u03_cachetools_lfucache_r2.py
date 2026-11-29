"""Tests for LFUCache risk points: __getitem__, __setitem__, __delitem__, popitem."""
from cachetools import LFUCache
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter

class TestLFUCachePopitem:
    """Test that popitem returns least frequently used item."""

    def test_popitem_returns_least_frequent(self):
        """Should return item with lowest counter value."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['b']
        _ = cache['b']
        _ = cache['c']
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1

    def test_popitem_with_different_frequencies(self):
        """Should correctly identify least frequent among varied counts."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['a']
        _ = cache['a']
        _ = cache['a']
        _ = cache['b']
        key, value = cache.popitem()
        assert key == 'c'
        assert value == 3
