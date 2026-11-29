"""Tests for MRUCache focusing on untested risk points and boundaries."""
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import warnings

from cachetools import MRUCache


class TestMRUCacheRiskPoints:
    """Tests targeting specific risk points in MRUCache implementation."""

    def test_getitem_with_missing_key_does_not_update_order(self):
        """L252: __missing__ may not store item - verify behavior when key is missing."""
        cache = MRUCache(maxsize=3)
        
        # Insert items to populate cache
        cache['a'] = 1
        cache['b'] = 2
        
        # 'c' does not exist yet, so __missing__ should be called but won't store it
        with pytest.raises(KeyError):
            _ = cache['c']
        
        # The order should still reflect only 'a' and 'b', with 'b' being most recent
        # because we accessed it last (via getitem which calls __update if key exists)
        # But since 'c' was missing, __update shouldn't have been called for 'c'
        # The order should be: a (oldest), b (most recent)
        keys = list(cache.keys())
        assert keys == ['a', 'b'], f"Expected ['a', 'b'], got {keys}"
    
    def test_getitem_nonexistent_triggers_missing_but_no_storage(self):
        """Verify that accessing a non-existent key doesn't add it to the cache."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        
        with pytest.raises(KeyError):
            cache['b']
        
        assert len(cache) == 1
        assert 'a' in cache
        assert 'b' not in cache
    
    def test_popitem_empty_cache_error_message_format(self):
        """L269: Check the exact error message format for empty cache."""
        cache = MRUCache(maxsize=0)
        
        with pytest.raises(KeyError) as exc_info:
            cache.popitem()
        
        msg = str(exc_info.value)
        # The message should contain the class name
        assert "MRUCache" in msg or "is empty" in msg.lower()
    
    def test_many_items_large_maxsize_differential(self):
        """Test with many items to exercise code paths at scale."""
        maxsize = 100
        cache = MRUCache(maxsize=maxsize)
        
        # Fill cache
        for i in range(50):
            cache[i] = i * 2
        
        # Access some items to change their recency
        for i in [10, 20, 30]:
            _ = cache[i]
        
        # Add more items to trigger evictions
        for i in range(50, 60):
            cache[i] = i * 2
        
        # Verify cache size
        assert len(cache) == maxsize
        
        # Verify that most recently used items are kept
        # Items 49-59 should be in cache (50 items added, 10 evicted from oldest)
        # But items 10, 20, 30 were accessed so they should also be kept
        # This tests the eviction logic at scale
        
        # Check that the cache contains expected items
        expected_in_cache = set(range(50, 60))  # These were added last
        for k in expected_in_cache:
            assert k in cache, f"Key {k} should be in cache"
    
    def test_setitem_updates_existing_item_moves_to_front(self):
        """Test that updating an existing item moves it to front (most recently used)."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Initially, order should be a (oldest), b, c (newest)
        keys_before = list(cache.keys())
        assert keys_before == ['a', 'b', 'c']
        
        # Update 'b' - it should move to front
        cache['b'] = 20
        
        keys_after = list(cache.keys())
        assert keys_after == ['a', 'c', 'b'], f"Expected ['a', 'c', 'b'], got {keys_after}"
    
    def test_delitem_removes_from_order_correctly(self):
        """Test that delitem removes the key from the order dict."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Delete middle element
        del cache['b']
        
        # Order should now be a, c
        keys = list(cache.keys())
        assert keys == ['a', 'c'], f"Expected ['a', 'c'], got {keys}"
        
        # Most recent should still be c
        assert cache.popitem()[0] == 'c'
    
    def test_access_pattern_preserves_mru_order(self):
        """Test that access pattern correctly maintains MRO order."""
        cache = MRUCache(maxsize=5)
        
        # Initial insertions
        for i in range(5):
            cache[i] = i
        
        # Access items in reverse order
        for i in range(4, -1, -1):
            _ = cache[i]
        
        # Now all items should be equally recent based on access
        # The order should reflect the last access pattern
        keys = list(cache.keys())
        # Last accessed should be first (0), then 1, etc.
        assert keys[0] == 0, f"First key should be 0, got {keys[0]}"
        assert keys[-1] == 4, f"Last key should be 4, got {keys[-1]}"
    
    def test_interleaved_operations_consistency(self):
        """Test consistency of interleaved operations."""
        cache = MRUCache(maxsize=4)
        
        cache['a'] = 1
        cache['b'] = 2
        _ = cache['a']  # Make 'a' most recent
        cache['c'] = 3
        del cache['b']
        
        # After these operations:
        # - 'b' was deleted
        # - 'a' was made most recent before 'c' was added
        # So order should be: a (oldest), c (newest)
        keys = list(cache.keys())
        assert keys == ['a', 'c'], f"Expected ['a', 'c'], got {keys}"
        assert cache.popitem()[0] == 'c'
    
    def test_popitem_sequence_matches_order(self):
        """Test that popitem returns items in correct MRO order."""
        cache = MRUCache(maxsize=3)
        cache['x'] = 1
        cache['y'] = 2
        cache['z'] = 3
        
        # Pop should return in LIFO order (z, y, x)
        result1 = cache.popitem()
        result2 = cache.popitem()
        result3 = cache.popitem()
        
        assert result1 == ('z', 3), f"First pop should be ('z', 3), got {result1}"
        assert result2 == ('y', 2), f"Second pop should be ('y', 2), got {result2}"
        assert result3 == ('x', 1), f"Third pop should be ('x', 1), got {result3}"
    
    @given(st.lists(st.integers(min_value=0, max_value=9), min_size=1, max_size=10))
    def test_random_sequence_eviction_consistency(self, values):
        """Differential test: random sequence of operations should behave consistently."""
        maxsize = 5
        cache = MRUCache(maxsize=maxsize)
        
        # Build a reference model
        ref_keys = []
        ref_values = {}
        ref_order = []  # Oldest to newest
        
        for val in values:
            key = val % 100  # Use modulo to create keys
            
            if key in ref_values:
                # Update existing
                ref_order.remove(key)
                ref_order.append(key)
                ref_values[key] = val
            else:
                # New item
                if len(ref_values) >= maxsize:
                    # Evict oldest
                    oldest = ref_order.pop(0)
                    del ref_values[oldest]
                
                ref_values[key] = val
                ref_order.append(key)
            
            # Sync cache
            cache[key] = val
        
        # Compare sizes
        assert len(cache) == len(ref_values)
        
        # Compare contents (order might differ due to implementation details, 
        # but all keys and values should match)
        cache_keys = set(cache.keys())
        ref_keys_set = set(ref_values.keys())
        assert cache_keys == ref_keys_set, f"Keys mismatch: {cache_keys} vs {ref_keys_set}"
        
        for k in cache_keys:
            assert cache[k] == ref_values[k], f"Value mismatch for key {k}: {cache[k]} vs {ref_values[k]}"
    
    def test_boundary_maxsize_one(self):
        """Test boundary condition with maxsize=1."""
        cache = MRUCache(maxsize=1)
        
        cache['a'] = 1
        cache['b'] = 2
        
        # Should only have 'b'
        assert len(cache) == 1
        assert 'b' in cache
        assert 'a' not in cache
        
        # Access 'a' (which doesn't exist)
        with pytest.raises(KeyError):
            _ = cache['a']
        
        # Cache should still only have 'b'
        assert len(cache) == 1
        assert 'b' in cache
