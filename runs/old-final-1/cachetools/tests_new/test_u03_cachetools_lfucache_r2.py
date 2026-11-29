"""Tests for LFUCache risk points: counter initialization, increment, and popitem logic."""
from cachetools import *
import pytest
from hypothesis import given, settings
from hypothesis.strategies import integers, lists
from collections import Counter
from cachetools import LFUCache

class TestPopItemLeastFrequentlyUsed:
    """Test that popitem returns the least frequently used item."""

    def test_popitem_returns_least_used(self):
        """popitem should return the item with lowest counter value."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'b' or key == 'c', 'Should return b or c (both have counter 1)'

    def test_popitem_with_different_counts(self):
        """popitem should return item with lowest count."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']
        key, value = cache.popitem()
        assert key == 'b', 'Should return b (counter 1) before a (counter 2)'

class TestFullCacheEviction:
    """Test eviction when cache is full."""

    def test_eviction_removes_least_used(self):
        """When full, should evict least frequently used."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']
        cache['c'] = 3
        assert 'b' not in cache, 'b should be evicted'
        assert 'a' in cache, 'a should remain'
        assert 'c' in cache, 'c should be added'
