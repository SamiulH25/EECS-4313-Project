from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUPopitemMostCommonSelection:
    """Test that popitem selects the least frequently used item correctly."""

    def test_popitem_selects_least_frequent_with_different_counts(self):
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['b']
        key, value = cache.popitem()
        assert value in (1, 3)

class TestLFUCounterWithEviction:
    """Test that counter is decremented correctly during eviction."""

    def test_counter_after_multiple_accesses_and_eviction(self):
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        _ = cache['a']
        _ = cache['a']
        cache['c'] = 3
        assert 'b' not in cache
        assert 'a' in cache
        assert 'c' in cache
