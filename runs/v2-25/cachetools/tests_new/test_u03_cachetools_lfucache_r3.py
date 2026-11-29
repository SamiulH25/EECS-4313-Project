"""Tests for LFUCache focusing on frequency tracking and eviction correctness."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import LFUCache

class TestLFUEvictionCorrectness:
    """Test eviction logic based on frequency."""

    def test_access_before_eviction_preserves_item(self):
        """Accessing an item before eviction should prevent it from being evicted."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']
        cache['c'] = 3
        assert 'a' in cache
        assert 'b' not in cache
        assert 'c' in cache
