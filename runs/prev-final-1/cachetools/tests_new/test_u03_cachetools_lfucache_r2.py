"""Tests for LFUCache to expose bugs in counter management and eviction."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUPopItemEviction:
    """Test that popitem correctly evicts least frequently used items."""

    def test_popitem_evicts_least_frequent(self):
        """The item with lowest frequency should be evicted."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['a']
        cache['a']
        key, _ = cache.popitem()
        assert key in ('b', 'c'), 'Should evict one of the least frequent items'
        assert key != 'a', 'Should not evict most frequent item'

class TestLFUBoundaryConditions:
    """Test boundary conditions and edge cases."""

    def test_popitem_with_varying_frequencies(self):
        """popitem should correctly identify least frequent."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['a']
        cache['a']
        cache['b']
        key, _ = cache.popitem()
        assert key == 'c', 'Should evict c (freq 1)'

class TestLFUFullCacheBehavior:
    """Test behavior when cache is full."""

    def test_full_cache_with_different_frequencies(self):
        """When cache is full with different frequencies, evict least frequent."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        _ = cache['a']
        cache['c'] = 3
        assert 'c' in cache
        assert 'b' not in cache
        assert 'a' in cache
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
