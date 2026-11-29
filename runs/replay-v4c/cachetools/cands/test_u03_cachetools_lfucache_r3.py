"""Tests for LFUCache focusing on risk points: __getitem__ frequency tracking, 
__setitem__ counter initialization, and empty cache behavior."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
from cachetools import LFUCache


class TestLFUGetItemFrequencyTracking:
    """Test that getitem correctly increments frequency counters."""

    def test_getitem_increments_frequency(self):
        """Accessing an item should increment its frequency count."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert cache.__counter['a'] == 1  # Initial set adds 1
        cache['a']  # Access should add another
        assert cache.__counter['a'] == 2

    def test_getitem_does_not_increment_if_key_not_in_cache(self):
        """If key not in cache (via __missing__), shouldn't crash or misbehave."""
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            cache['nonexistent']

    @given(st.integers(min_value=1, max_value=100))
    @settings(max_examples=20)
    def test_repeated_getitem_increments_correctly(self, n):
        """Repeated accesses should increment by exactly n times."""
        cache = LFUCache(maxsize=100)
        cache['x'] = 1
        for _ in range(n):
            cache['x']
        assert cache.__counter['x'] == n + 1  # 1 from setitem + n gets


class TestLFUSetItemCounterInitialization:
    """Test that setitem initializes counters correctly for new items."""

    def test_setitem_new_item_starts_at_freq_1(self):
        """A newly inserted item should start with frequency 1."""
        cache = LFUCache(maxsize=5)
        cache['new'] = 42
        assert cache.__counter['new'] == 1

    def test_setitem_existing_item_increments(self):
        """Setting an existing item should increase its frequency."""
        cache = LFUCache(maxsize=5)
        cache['existing'] = 1
        assert cache.__counter['existing'] == 1
        cache['existing'] = 2  # Update value, should also increment freq
        assert cache.__counter['existing'] == 2

    def test_setitem_updates_counter_on_overwrite(self):
        """Overwriting a key should update the counter to reflect total accesses."""
        cache = LFUCache(maxsize=5)
        cache['k'] = 1
        cache['k'] = 2
        cache['k'] = 3
        assert cache.__counter['k'] == 3


class TestLFUEmptyCacheBehavior:
    """Test edge cases with empty cache."""

    def test_popitem_empty_raises_keyerror(self):
        """popitem on empty cache should raise KeyError."""
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_contains_on_empty_cache(self):
        """Empty cache should not contain any keys."""
        cache = LFUCache(maxsize=5)
        assert 'anykey' not in cache

    def test_len_empty_cache(self):
        """Empty cache should have length 0."""
        cache = LFUCache(maxsize=5)
        assert len(cache) == 0

    def test_iter_empty_cache(self):
        """Iterating over empty cache should yield nothing."""
        cache = LFUCache(maxsize=5)
        keys = list(cache)
        assert keys == []


class TestLFUEvictionLogic:
    """Test that eviction removes least frequently used items."""

    def test_evicts_least_frequent_when_full(self):
        """When cache is full, least frequent item should be evicted."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1  # freq: a=1
        cache['b'] = 2  # freq: a=1, b=1
        cache['c'] = 3  # Should evict one of a or b (both freq 1)
        # One of them should remain with freq 1, c has freq 1
        assert len(cache) == 2
        assert 'c' in cache

    def test_evicts_less_frequent_over_more_frequent(self):
        """Item with lower frequency should be evicted before higher frequency."""
        cache = LFUCache(maxsize=2)
        cache['hot'] = 1  # freq: hot=1
        cache['cold'] = 2  # freq: hot=1, cold=1
        cache['hot']  # Now hot has freq 2
        cache['warm'] = 3  # Should evict cold (freq 1) vs hot (freq 2)
        assert 'cold' not in cache
        assert 'hot' in cache
        assert 'warm' in cache


class TestLFUMultipleKeysWithDifferentFrequencies:
    """Test behavior when multiple keys have different frequencies."""

    def test_accesses_increase_priority_for_eviction(self):
        """More accessed items should stay when cache fills up."""
        cache = LFUCache(maxsize=3)
        cache['rare'] = 1  # freq: rare=1
        cache['common'] = 2  # freq: rare=1, common=1
        cache['common']  # freq: rare=1, common=2
        cache['rare'] = 3  # freq: rare=2, common=2
        cache['rare']  # freq: rare=3, common=2
        cache['another'] = 4  # Should evict common (freq 2) < rare (freq 3)
        assert 'common' not in cache
        assert 'rare' in cache
        assert 'another' in cache

    def test_tie_breaking_deterministic(self):
        """When frequencies are equal, eviction should be deterministic."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1  # freq: a=1
        cache['b'] = 2  # freq: a=1, b=1
        cache['c'] = 3  # Evicts one of a or b deterministically
        assert len(cache) == 2
        assert 'c' in cache


class TestLFUCounterConsistency:
    """Test that counter stays consistent with cache contents."""

    def test_counter_matches_cache_length(self):
        """Counter should have same number of entries as cache."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache.__counter) == 3
        assert len(cache) == 3

    def test_delitem_removes_from_counter(self):
        """Deleting an item should remove it from counter."""
        cache = LFUCache(maxsize=5)
        cache['x'] = 1
        del cache['x']
        assert 'x' not in cache.__counter
        assert len(cache) == 0

    def test_setdefault_preserves_frequency(self):
        """setdefault on existing key should preserve frequency."""
        cache = LFUCache(maxsize=5)
        cache['existing'] = 1
        result = cache.setdefault('existing', 999)
        assert result == 1
        # Frequency should still be 2 (one from setitem, one from setdefault accessing)
        assert cache.__counter['existing'] == 2


class TestLFUPopitemReturnsCorrectPair:
    """Test that popitem returns correct key-value pair."""

    def test_popitem_returns_least_frequent(self):
        """popitem should return the least frequently used item."""
        cache = LFUCache(maxsize=3)
        cache['hot'] = 1  # freq: hot=1
        cache['cold'] = 2  # freq: hot=1, cold=1
        cache['hot']  # freq: hot=2, cold=1
        key, value = cache.popitem()
        assert key == 'cold'
        assert value == 2

    def test_popitem_removes_item_from_cache(self):
        """popitem should remove the item from cache."""
        cache = LFUCache(maxsize=5)
        cache['to_remove'] = 42
        key, value = cache.popitem()
        assert key == 'to_remove'
        assert value == 42
        assert 'to_remove' not in cache


class TestLFUDifferentialModelBased:
    """Differential tests comparing LFUCache against a reference model."""

    def test_against_reference_model_random_operations(self):
        """Compare LFUCache behavior against reference implementation."""
        import random
        
        def reference_lfu():
            class RefLFU:
                def __init__(self, maxsize):
                    self._cache = {}
                    self._freq = {}
                    self._maxsize = maxsize
                
                def __getitem__(self, key):
                    if key not in self._cache:
                        raise KeyError(key)
                    self._freq[key] = self._freq.get(key, 0) + 1
                    return self._cache[key]
                
                def __setitem__(self, key, value):
                    if key in self._cache:
                        self._freq[key] = self._freq.get(key, 0) + 1
                    else:
                        self._freq[key] = 1
                    self._cache[key] = value
                    while len(self._cache) > self._maxsize:
                        min_freq = min(v for v in self._freq.values())
                        candidates = [k for k, v in self._freq.items() if v == min_freq]
                        if len(candidates) == 1:
                            victim = candidates[0]
                        else:
                            victim = random.choice(candidates)
                        del self._cache[victim]
                        del self._freq[victim]
                
                def __delitem__(self, key):
                    del self._cache[key]
                    del self._freq[key]
                
                def __contains__(self, key):
                    return key in self._cache
                
                def __len__(self):
                    return len(self._cache)
                
                def __iter__(self):
                    return iter(self._cache)
            
            return RefLFU(5)
        
        ref = reference_lfu()
        lfu = LFUCache(maxsize=5)
        
        operations = [
            ('a', 1), ('b', 2), ('c', 3), ('d', 4), ('e', 5),  # Fill cache
            ('a',), ('b',),  # Access some
            ('f', 6),  # Should evict something
            ('a',), ('b',), ('c',),  # Access more
        ]
        
        for op in operations:
            if len(op) == 2:
                key, value = op
                ref[key] = value
                lfu[key] = value
            else:
                key = op[0]
                ref[key]
                lfu[key]
        
        # Check that both caches have same keys
        assert set(ref._cache.keys()) == set(lfu)
        # Check values match
        for key in ref._cache:
            assert ref._cache[key] == lfu[key]
        # Check lengths match
        assert len(ref._cache) == len(lfu)

    def test_frequency_tracking_across_many_operations(self):
        """Verify frequency tracking is accurate after many operations."""
        cache = LFUCache(maxsize=10)
        keys = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']
        
        # Initialize all
        for k in keys:
            cache[k] = 1
        
        # Access pattern: a accessed 5 times, b 3 times, others once
        for _ in range(5):
            cache['a']
        for _ in range(3):
            cache['b']
        for k in ['c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']:
            cache[k]
        
        # Frequencies should be: a=6, b=4, others=2
        expected_freqs = {'a': 6, 'b': 4}
        for k in keys:
            if k in expected_freqs:
                assert cache.__counter[k] == expected_freqs[k], f"Key {k} has freq {cache.__counter[k]}, expected {expected_freqs[k]}"
            else:
                assert cache.__counter[k] == 2, f"Key {k} has freq {cache.__counter[k]}, expected 2"
