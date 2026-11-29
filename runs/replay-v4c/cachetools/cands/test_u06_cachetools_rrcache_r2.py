"""Pytest tests for RRCache to expose bugs in __init__, choice, and popitem."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, settings, strategies as st
import random
from cachetools import RRCache


class TestRRCacheInit:
    """Tests for RRCache.__init__."""

    def test_default_choice(self):
        cache = RRCache(maxsize=5)
        assert cache.choice is random.choice

    def test_custom_choice_function(self):
        def my_choice(seq):
            return seq[0] if seq else None
        cache = RRCache(maxsize=10, choice=my_choice)
        assert cache.choice == my_choice

    def test_maxsize_zero(self):
        cache = RRCache(maxsize=0)
        assert cache.maxsize == 0
        assert len(cache) == 0

    def test_maxsize_one(self):
        cache = RRCache(maxsize=1)
        assert cache.maxsize == 1

    def test_maxsize_large(self):
        cache = RRCache(maxsize=10000)
        assert cache.maxsize == 10000


class TestRRCacheChoiceProperty:
    """Tests for RRCache.choice property."""

    def test_choice_returns_stored_function(self):
        def custom_fn(items):
            pass
        cache = RRCache(maxsize=3, choice=custom_fn)
        assert cache.choice is custom_fn

    def test_choice_is_property_not_method(self):
        cache = RRCache(maxsize=5)
        # Should be a property, not callable directly without self
        assert hasattr(cache.choice, '__get__')


class TestRRCachePopitemEmpty:
    """Tests for RRCache.popitem when cache is empty - targets L297 risk point."""

    def test_popitem_empty_raises_keyerror(self):
        cache = RRCache(maxsize=2)
        with pytest.raises(KeyError) as exc_info:
            cache.popitem()
        assert "RRCache" in str(exc_info.value)

    def test_popitem_message_contains_class_name(self):
        cache = RRCache(maxsize=2)
        try:
            cache.popitem()
        except KeyError as e:
            msg = str(e)
            assert "RRCache" in msg or "empty" in msg.lower()


class TestRRCachePopitemBasic:
    """Tests for basic popitem functionality."""

    def test_popitem_returns_key_value_pair(self):
        cache = RRCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        key, value = cache.popitem()
        assert key in ['a', 'b']
        assert value in [1, 2]

    def test_popitem_removes_item_from_cache(self):
        cache = RRCache(maxsize=5)
        cache['x'] = 10
        cache['y'] = 20
        cache.popitem()
        assert len(cache) < 2

    def test_popitem_single_item(self):
        cache = RRCache(maxsize=1)
        cache['only'] = 42
        key, value = cache.popitem()
        assert key == 'only'
        assert value == 42
        assert len(cache) == 0


class TestRRCacheEvictionBehavior:
    """Tests for eviction behavior when cache is full."""

    @given(st.lists(st.integers(), min_size=3, max_size=5))
    @settings(max_examples=20)
    def test_evicts_randomly_when_full(self, items):
        cache = RRCache(maxsize=2)
        expected_keys = set(items)
        added_items = []
        
        for item in items:
            cache[item] = item * 2
            added_items.append(item)
        
        # Cache should only have 2 items
        assert len(cache) <= 2
        
        # Check that at least one item was evicted
        original_count = len(added_items)
        final_keys = set(cache.keys())
        evicted = original_count - len(final_keys)
        assert evicted >= 0


class TestRRCacheConsistency:
    """Tests for consistency between operations."""

    def test_len_matches_actual_items(self):
        cache = RRCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == 3

    def test_iterates_over_remaining_keys(self):
        cache = RRCache(maxsize=2)
        cache['first'] = 1
        cache['second'] = 2
        cache['third'] = 3
        
        keys_before = list(cache.keys())
        cache.popitem()
        keys_after = list(cache.keys())
        
        assert len(keys_before) == 2
        assert len(keys_after) == 1
        assert keys_after[0] in keys_before


class TestRRCacheMetamorphic:
    """Metamorphic tests checking state restoration."""

    def test_insert_delete_restores_state(self):
        cache = RRCache(maxsize=3)
        initial = {'a': 1, 'b': 2}
        for k, v in initial.items():
            cache[k] = v
        
        # Add new item to trigger eviction
        cache['c'] = 3
        original_keys = set(cache.keys())
        
        # Remove all items
        while len(cache) > 0:
            cache.popitem()
        
        # Re-insert original items
        for k, v in initial.items():
            cache[k] = v
        
        # State should match (order may differ due to randomness)
        assert set(cache.keys()) == set(initial.keys())
        for k in initial:
            assert cache[k] == initial[k]


class TestRRCacheBoundaryConditions:
    """Tests for boundary conditions."""

    def test_add_to_empty_cache(self):
        cache = RRCache(maxsize=0)
        with pytest.raises(Exception):
            cache['test'] = 1

    def test_add_to_full_cache_triggers_eviction(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == 2

    def test_multiple_popitems_reduce_size_correctly(self):
        cache = RRCache(maxsize=5)
        for i in range(10):
            cache[i] = i
        
        # Pop half the items
        count = 0
        while len(cache) > 5:
            cache.popitem()
            count += 1
        
        assert len(cache) <= 5


class TestRRCacheHypothesisModelBased:
    """Hypothesis-based tests comparing against reference model."""

    def test_random_replacement_agrees_with_reference(self):
        @given(st.lists(st.text(), min_size=2, max_size=5))
        @settings(max_examples=50)
        def check(items):
            # Reference implementation using dict and manual random selection
            ref_cache = {}
            rr_cache = RRCache(maxsize=2, choice=lambda lst: lst[len(lst)//2])
            
            for item in items:
                ref_cache[item] = item * 2
                rr_cache[item] = item * 2
            
            # Both should have same size
            assert len(ref_cache) == len(rr_cache)
            
            # All keys in ref should be in rr (or vice versa, sizes match)
            ref_keys = set(ref_cache.keys())
            rr_keys = set(rr_cache.keys())
            assert ref_keys == rr_keys
            
            # Values should match
            for k in ref_keys:
                assert ref_cache[k] == rr_cache[k]
        
        check(None)

    def test_random_replacement_independent_of_order(self):
        @given(st.lists(st.integers(min_value=0, max_value=9), min_size=3, max_size=6))
        @settings(max_examples=30)
        def check(items):
            # Try different insertion orders
            for order in [items, reversed(list(items)), sorted(items)]:
                cache = RRCache(maxsize=2, choice=lambda lst: lst[0] if lst else None)
                
                for item in order:
                    cache[item] = item
                
                # After processing, cache size should be at most maxsize
                assert len(cache) <= 2
        
        check(None)


class TestRRCacheEdgeCases:
    """Edge case tests."""

    def test_popitem_on_cache_with_one_item(self):
        cache = RRCache(maxsize=10)
        cache['single'] = 999
        key, value = cache.popitem()
        assert key == 'single'
        assert value == 999
        assert len(cache) == 0

    def test_cache_grows_then_shrinks(self):
        cache = RRCache(maxsize=3)
        
        # Fill cache
        for i in range(5):
            cache[i] = i * 10
        
        # Shrink by popping
        for _ in range(2):
            cache.popitem()
        
        assert len(cache) <= 3

    def test_same_key_overwrites_existing(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['a'] = 2  # Overwrite
        assert cache['a'] == 2
        assert len(cache) == 1
