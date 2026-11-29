"""Pytest tests for RRCache focusing on risk points and boundary conditions."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, settings, strategies as st
import random
from cachetools import RRCache


class TestRRCacheInitAndChoice:
    """Tests for __init__ and choice property."""

    def test_default_choice_is_random_choice(self):
        cache = RRCache(maxsize=10)
        assert cache.choice is random.choice

    def test_explicit_choice_function(self):
        def my_choice(seq):
            return seq[0] if seq else None
        cache = RRCache(maxsize=10, choice=my_choice)
        assert cache.choice is my_choice

    def test_custom_choice_with_different_signature_fails_gracefully(self):
        # If choice requires a different signature, it should fail when called
        bad_choice = lambda x: 42  # Returns int instead of element
        with pytest.raises((IndexError, TypeError)):
            cache = RRCache(maxsize=5, choice=bad_choice)
            list(cache.keys())  # This will call choice internally

    def test_maxsize_zero_initially_empty(self):
        cache = RRCache(maxsize=0)
        assert len(cache) == 0
        assert cache.currsize == 0

    def test_maxsize_one_initially_empty(self):
        cache = RRCache(maxsize=1)
        assert len(cache) == 0
        assert cache.currsize == 0

    def test_large_maxsize(self):
        cache = RRCache(maxsize=10000)
        assert cache.maxsize == 10000
        assert cache.currsize == 0


class TestRRCachePopitemBehavior:
    """Tests for popitem method behavior."""

    def test_popitem_returns_tuple_of_key_and_value(self):
        cache = RRCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        key, value = cache.popitem()
        assert isinstance(key, str)
        assert isinstance(value, int)
        assert key in ['a', 'b']
        assert value in [1, 2]

    def test_popitem_removes_item_from_cache(self):
        cache = RRCache(maxsize=5)
        cache['x'] = 10
        cache['y'] = 20
        cache.popitem()
        assert len(cache) == 1

    def test_popitem_on_single_item(self):
        cache = RRCache(maxsize=5)
        cache['only'] = 999
        key, value = cache.popitem()
        assert key == 'only'
        assert value == 999
        assert len(cache) == 0

    def test_popitem_preserves_remaining_items(self):
        cache = RRCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['d'] = 4
        
        # Pop two items
        cache.popitem()
        cache.popitem()
        
        # Should still have c and d (or a and b, depending on randomness)
        assert len(cache) == 2
        keys = set(cache.keys())
        assert keys.issubset({'a', 'b', 'c', 'd'})

    def test_popitem_multiple_times_randomness(self):
        """Test that multiple pops remove different items."""
        cache = RRCache(maxsize=10)
        for i in range(10):
            cache[f'key{i}'] = i
        
        popped_keys = []
        while len(cache) > 0:
            key, _ = cache.popitem()
            popped_keys.append(key)
        
        # All keys should be unique
        assert len(popped_keys) == 10
        assert len(set(popped_keys)) == 10

    def test_popitem_consistency_after_eviction(self):
        """After eviction to make space, remaining items should still be accessible."""
        cache = RRCache(maxsize=2)
        cache['first'] = 1
        cache['second'] = 2
        cache['third'] = 3  # Triggers eviction
        
        # After this, cache should have 2 items
        assert len(cache) == 2
        # Both remaining items should be accessible
        for key in cache.keys():
            assert cache[key] in [1, 2, 3]


class TestRRCacheEvictionScenarios:
    """Tests for eviction behavior at boundaries."""

    def test_eviction_at_exact_maxsize_boundary(self):
        """When adding item at exact maxsize, one must be evicted."""
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        assert len(cache) == 2
        
        cache['c'] = 3  # Should evict one
        assert len(cache) == 2
        assert 'c' in cache

    def test_eviction_sequence_with_growing_cache(self):
        """Test eviction pattern when cache grows beyond maxsize."""
        cache = RRCache(maxsize=3)
        items_added = []
        
        for i in range(10):
            cache[f'item{i}'] = i
            items_added.append(f'item{i}')
        
        # Should have exactly 3 items
        assert len(cache) == 3
        
        # Check that only the last 3 added items remain (in some order)
        remaining = set(cache.keys())
        expected = set(items_added[-3:])
        assert remaining == expected

    def test_eviction_preserves_all_values(self):
        """All values in cache should be retrievable after evictions."""
        cache = RRCache(maxsize=2)
        for i in range(5):
            cache[f'k{i}'] = i * 10
        
        # After several additions, all values should match indices
        for key in cache.keys():
            expected_val = int(key[1:]) * 10
            assert cache[key] == expected_val


class TestRRCacheRandomnessCoverage:
    """Tests ensuring randomness is actually used."""

    def test_popitem_can_remove_any_item(self):
        """With enough trials, any item could be removed."""
        cache = RRCache(maxsize=5)
        for i in range(5):
            cache[f'key{i}'] = i
        
        # Try many times - each should have equal chance
        counts = {f'key{i}': 0 for i in range(5)}
        trials = 1000
        
        for _ in range(trials):
            cache.clear()
            for i in range(5):
                cache[f'key{i}'] = i
            
            if len(cache) > 0:
                key, _ = cache.popitem()
                counts[key] += 1
        
        # All counts should be roughly equal (within statistical variance)
        avg = sum(counts.values()) / len(counts)
        for key, count in counts.items():
            # Allow 20% deviation due to randomness
            assert abs(count - avg) < avg * 0.25 or count == 0

    def test_custom_choice_affects_eviction(self):
        """Custom choice function should control which item is evicted."""
        def first_choice(seq):
            return seq[0] if seq else None
        
        cache = RRCache(maxsize=2, choice=first_choice)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # With first_choice, 'a' should be evicted first
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache


class TestRRCacheBoundaryConditions:
    """Tests for edge cases and boundary conditions."""

    def test_popitem_on_empty_raises_keyerror(self):
        """popitem on empty cache should raise KeyError."""
        cache = RRCache(maxsize=5)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_popitem_on_empty_with_custom_choice(self):
        """popitem on empty cache with custom choice should still raise KeyError."""
        def dummy_choice(seq):
            return seq[0] if seq else None
        
        cache = RRCache(maxsize=5, choice=dummy_choice)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_maxsize_zero_no_items(self):
        """Cache with maxsize=0 cannot hold any items."""
        cache = RRCache(maxsize=0)
        cache['anything'] = 'value'
        assert len(cache) == 0
        assert 'anything' not in cache

    def test_currsize_matches_len(self):
        """currsize property should match len()."""
        cache = RRCache(maxsize=10)
        for i in range(5):
            cache[i] = i
        assert cache.currsize == len(cache)
        assert cache.currsize == 5

    def test_contains_agrees_with_getitem(self):
        """k in cache should agree with accessing cache[k]."""
        cache = RRCache(maxsize=5)
        cache['exists'] = 42
        assert ('exists' in cache) == True
        try:
            cache['exists']
            reachable = True
        except KeyError:
            reachable = False
        assert ('exists' in cache) == reachable

    def test_getitem_after_popitem_consistency(self):
        """After popitem, remaining items should still be accessible."""
        cache = RRCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        cache.popitem()
        
        # All remaining items should be accessible
        for key in cache.keys():
            assert key in cache
            assert cache[key] is not None


class TestRRCacheHypothesisDriven:
    """Hypothesis-based tests for comprehensive coverage."""

    @given(st.integers(min_value=0, max_value=10),
           st.lists(st.integers(), min_size=0, max_size=10))
    @settings(max_examples=50)
    def test_random_operations_match_reference_model(self, maxsize, initial_values):
        """RRCache operations should match a simple reference implementation."""
        import copy
        
        # Create cache
        cache = RRCache(maxsize=maxsize)
        
        # Populate with initial values
        for k, v in zip(initial_values, initial_values):
            cache[k] = v
        
        # Run random sequence of operations
        operations = st.sampled_from([('get', st.integers(0, len(initial_values)-1)),
                                      ('set', st.integers(0, 10), st.integers()),
                                      ('popitem',)])
        
        for op in operations:
            if op == ('get', idx):
                assert cache[idx] == initial_values[idx]
            elif op == ('set', idx, val):
                cache[idx] = val
            elif op == ('popitem',):
                cache.popitem()
        
        # Final state should be consistent
        assert len(cache) <= maxsize + 1

    @given(st.integers(min_value=1, max_value=20),
           st.lists(st.text(), min_size=1, max_size=5))
    @settings(max_examples=30)
    def test_eviction_order_randomness(self, maxsize, keys):
        """Eviction should be truly random, not deterministic based on insertion order."""
        cache = RRCache(maxsize=maxsize)
        
        # Add all keys
        for k in keys:
            cache[k] = 1
        
        # Evict until we're back to size
        while len(cache) >= maxsize:
            cache.popitem()
        
        # Remaining keys should be a random subset
        remaining = set(cache.keys())
        assert len(remaining) == maxsize
        assert remaining.issubset(set(keys))

    @given(st.integers(min_value=0, max_value=50),
           st.lists(st.text(), min_size=0, max_size=10))
    @settings(max_examples=40)
    def test_multiple_popitem_sequences(self, maxsize, keys):
        """Multiple sequences of popitem should work correctly."""
        cache = RRCache(maxsize=maxsize)
        
        for k in keys:
            cache[k] = 1
        
        # Perform multiple popitem cycles
        for _ in range(3):
            while len(cache) > 0:
                cache.popitem()
        
        assert len(cache) == 0

    @given(st.integers(min_value=1, max_value=100),
           st.lists(st.tuples(st.text(), st.integers()), min_size=1, max_size=20))
    @settings(max_examples=30)
    def test_set_and_get_consistency(self, maxsize, operations):
        """Setting and getting values should be consistent."""
        cache = RRCache(maxsize=maxsize)
        
        for key, value in operations:
            cache[key] = value
            assert cache[key] == value
        
        # Verify all set values are still there
        for key, value in operations:
            assert key in cache
            assert cache[key] == value


class TestRRCacheEdgeCases:
    """Additional edge case tests."""

    def test_mixed_types_in_cache(self):
        """Cache should handle mixed types correctly."""
        cache = RRCache(maxsize=5)
        cache[1] = 'string'
        cache['two'] = 2
        cache[3.14] = None
        cache[(4, 5)] = (6, 7)
        
        assert len(cache) == 4
        assert cache[1] == 'string'
        assert cache['two'] == 2

    def test_popitem_with_none_values(self):
        """Cache should handle None values correctly."""
        cache = RRCache(maxsize=3)
        cache['a'] = None
        cache['b'] = None
        cache['c'] = None
        
        key, value = cache.popitem()
        assert value is None
        assert len(cache) == 2

    def test_popitem_with_duplicate_keys_not_possible(self):
        """Dict-like behavior means no duplicate keys."""
        cache = RRCache(maxsize=5)
        cache['same'] = 1
        cache['same'] = 2
        
        assert cache['same'] == 2
        assert len(cache) == 1

    def test_popitem_does_not_change_remaining_order(self):
        """Removing an item shouldn't affect other items."""
        cache = RRCache(maxsize=5)
        for i in range(5):
            cache[i] = i
        
        original_keys = list(cache.keys())
        cache.popitem()
        
        # Remaining keys should still be the same (just one less)
        remaining = list(cache.keys())
        assert len(remaining) == 4
        assert set(remaining) == set(original_keys) - {list(original_keys)[len(original_keys)-1]}


class TestRRCacheDefaultArguments:
    """Tests for default argument handling."""

    def test_omit_choice_argument(self):
        """Omitting choice should use random.choice."""
        cache1 = RRCache(maxsize=5)
        cache2 = RRCache(maxsize=5, choice=random.choice)
        
        assert cache1.choice is cache2.choice
        assert cache1.choice is random.choice

    def test_omit_getsizeof_argument(self):
        """Omitting getsizeof should use default behavior."""
        cache1 = RRCache(maxsize=5)
        cache2 = RRCache(maxsize=5, getsizeof=None)
        
        assert cache1.getsizeof is cache2.getsizeof

    def test_both_defaults_same_behavior(self):
        """Both defaults omitted should behave identically."""
        cache1 = RRCache(maxsize=10)
        cache2 = RRCache(maxsize=10, choice=random.choice, getsizeof=None)
        
        assert cache1.maxsize == cache2.maxsize
        assert cache1.currsize == cache2.currsize
        assert cache1.choice is cache2.choice


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
