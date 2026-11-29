"""Tests for LFUCache focusing on risk points in __getitem__, __setitem__, __delitem__, popitem."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import LFUCache
from collections import Counter

class TestLFUCachePopitem:
    """Tests for popitem behavior in LFU cache."""

    def test_lfu_popitem_returns_least_frequently_used(self):
        """Test that popitem returns item with lowest frequency."""
        cache = LFUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['a']
        _ = cache['a']
        _ = cache['b']
        key, value = cache.popitem()
        assert key == 'c'
        assert value == 3

    def test_lfu_popitem_with_different_frequencies(self):
        """Test popitem with items having different frequencies."""
        cache = LFUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['a']
        _ = cache['a']
        _ = cache['b']
        _ = cache['b']
        _ = cache['c']
        key, value = cache.popitem()
        assert key == 'c'

    def test_lfu_popitem_with_three_items_varying_freq(self):
        """Test popitem with three items and varying frequencies."""
        cache = LFUCache(maxsize=10)
        cache['x'] = 1
        cache['y'] = 2
        cache['z'] = 3
        _ = cache['x']
        _ = cache['x']
        _ = cache['y']
        key, value = cache.popitem()
        assert key == 'z'
        assert value == 3

class TestLFUCacheEviction:
    """Tests for LFU eviction behavior."""

    def test_lfu_eviction_considers_frequency_not_recency(self):
        """Test that eviction is based on frequency, not recency."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        for _ in range(3):
            _ = cache['a']
        for _ in range(3):
            _ = cache['b']
        cache['d'] = 4
        assert 'c' not in cache
        assert 'd' in cache

class TestLFUCacheCounterWithHypothesis:
    """Hypothesis tests for counter operations."""

    @given(st.lists(st.integers(min_value=1, max_value=5), min_size=1, max_size=5))
    def test_lfu_popitem_returns_least_frequent_from_random_sequence(self, frequencies):
        """Test popitem returns least frequent item from random sequence."""
        cache = LFUCache(maxsize=len(frequencies))
        for i, freq in enumerate(frequencies):
            cache[f'key{i}'] = i
            for _ in range(freq):
                _ = cache[f'key{i}']
        min_freq = min(frequencies)
        min_keys = [i for i, f in enumerate(frequencies) if f == min_freq]
        key, value = cache.popitem()
        assert key in [f'key{i}' for i in min_keys]

    @given(st.lists(st.integers(min_value=1, max_value=5), min_size=3, max_size=5))
    def test_lfu_popitem_with_multiple_items_varying_freq(self, freqs):
        """Test popitem with multiple items having varying frequencies."""
        cache = LFUCache(maxsize=len(freqs))
        for i, freq in enumerate(freqs):
            cache[f'key{i}'] = i
            for _ in range(freq):
                _ = cache[f'key{i}']
        min_freq = min(freqs)
        min_keys = [i for i, f in enumerate(freqs) if f == min_freq]
        key, value = cache.popitem()
        assert key in [f'key{i}' for i in min_keys]
