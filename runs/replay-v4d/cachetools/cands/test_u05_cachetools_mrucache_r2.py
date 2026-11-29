from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import MRUCache
import collections


class TestMRUCacheOrdering:
    """Test that MRU cache maintains correct most-recently-used ordering."""

    def test_getitem_updates_to_most_recent(self):
        """Accessing an item should move it to the end (most recent)."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        # Access 'a' - it should become most recent
        _ = cache['a']
        # Now order should be b, a (a is mru)
        keys = list(cache.__dict__.get('_MRUCache__order', {}).keys())
        assert keys == ['b', 'a'], f"Expected ['b', 'a'], got {keys}"

    def test_setitem_existing_moves_to_end(self):
        """Setting an existing key should move it to the end (most recent)."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        # Update 'a' - it should become most recent
        cache['a'] = 10
        keys = list(cache.__dict__.get('_MRUCache__order', {}).keys())
        assert keys == ['b', 'a'], f"Expected ['b', 'a'], got {keys}"

    def test_delitem_removes_from_order(self):
        """Deleting a key should remove it from the order dict."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        del cache['a']
        keys = list(cache.__dict__.get('_MRUCache__order', {}).keys())
        assert keys == ['b'], f"Expected ['b'], got {keys}"

    def test_popitem_returns_most_recent(self):
        """popitem should return the most recently used item."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'c', f"Expected 'c' (most recent), got '{key}'"
        assert value == 3

    def test_popitem_after_access_returns_accessed(self):
        """After accessing an item, popitem should return that accessed item."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['b']  # Access 'b', making it most recent
        key, value = cache.popitem()
        assert key == 'b', f"Expected 'b' (accessed/most recent), got '{key}'"

    def test_eviction_removes_least_recent(self):
        """When full, eviction should remove the least recently used item."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Should evict 'a' (least recent)
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache

    def test_eviction_after_access_removes_correct_item(self):
        """Eviction after access should remove the truly least recently used."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Evicts 'a'
        # Now cache has b, c with c being mru
        cache['d'] = 4  # Should evict 'b' (now least recent)
        assert 'b' not in cache
        assert 'c' in cache
        assert 'd' in cache


class TestMRUCacheBoundaryConditions:
    """Test boundary conditions for MRU cache operations."""

    def test_maxsize_one(self):
        """Cache with maxsize=1 should only hold one item."""
        cache = MRUCache(maxsize=1)
        cache['a'] = 1
        assert len(cache) == 1
        cache['b'] = 2
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_maxsize_zero(self):
        """Cache with maxsize=0 should reject all items."""
        cache = MRUCache(maxsize=0)
        cache['a'] = 1
        assert len(cache) == 0
        assert 'a' not in cache

    def test_empty_cache_popitem_raises(self):
        """popitem on empty cache should raise KeyError."""
        cache = MRUCache(maxsize=1)
        with pytest.raises(KeyError, match="MRUCache is empty"):
            cache.popitem()

    def test_contains_with_access(self):
        """'in' operator should work and not affect ordering."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        assert 'a' in cache
        assert 'b' in cache
        keys = list(cache.__dict__.get('_MRUCache__order', {}).keys())
        assert keys == ['a', 'b']

    def test_len_matches_actual_items(self):
        """len() should reflect actual number of items."""
        cache = MRUCache(maxsize=5)
        assert len(cache) == 0
        cache['a'] = 1
        assert len(cache) == 1
        del cache['a']
        assert len(cache) == 0


class TestMRUCacheUpdateMethod:
    """Test the __update method directly."""

    def test_update_moves_key_to_end_if_exists(self):
        """update should move existing key to end."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache._MRUCache__update('a')
        keys = list(cache._MRUCache__order.keys())
        assert keys == ['b', 'a']

    def test_update_adds_new_key_at_end(self):
        """update should add new key at end."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache._MRUCache__update('b')
        keys = list(cache._MRUCache__order.keys())
        assert keys == ['a', 'b']

    def test_update_does_not_modify_nonexistent_key(self):
        """update on nonexistent key should just add it."""
        cache = MRUCache(maxsize=3)
        cache._MRUCache__update('x')
        keys = list(cache._MRUCache__order.keys())
        assert keys == ['x']


class TestMRUCacheConsistency:
    """Test consistency between different operations."""

    def test_iter_and_keys_match(self):
        """iter() and keys() should produce same result."""
        cache = MRUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        iter_result = list(cache)
        keys_result = list(cache.keys())
        assert iter_result == keys_result

    def test_get_and_contains_consistent(self):
        """get() and 'in' should be consistent."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        assert cache.get('a') == 1
        assert 'a' in cache
        assert cache.get('nonexistent') is None
        assert 'nonexistent' not in cache

    def test_pop_and_contains_consistent(self):
        """pop() and 'in' should be consistent."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        val = cache.pop('a')
        assert val == 1
        assert 'a' not in cache

    def test_setdefault_and_contains_consistent(self):
        """setdefault() and 'in' should be consistent."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        result = cache.setdefault('a', 99)
        assert result == 1
        assert 'a' in cache
        result = cache.setdefault('b', 2)
        assert result == 2
        assert 'b' in cache


class TestMRUCacheDifferentialReference:
    """Differential tests against a reference implementation."""

    @pytest.mark.parametrize("maxsize", [1, 2, 5, 10])
    def test_reference_insert_only(self, maxsize):
        """Insert-only operations should match reference behavior."""
        ref = collections.OrderedDict()
        cache = MRUCache(maxsize=maxsize)
        
        for i in range(20):
            cache[i] = i
            ref[i] = i
            
            if len(ref) > maxsize:
                oldest_key = next(iter(ref))
                del ref[oldest_key]
            
            # Check order matches (reverse because OrderedDict is insertion-ordered)
            expected_order = list(ref.keys())
            actual_order = list(cache._MRUCache__order.keys())
            assert expected_order == actual_order, \
                f"At step {i}: expected {expected_order}, got {actual_order}"

    @pytest.mark.parametrize("maxsize", [1, 2, 5])
    def test_reference_with_access_pattern(self, maxsize):
        """Access pattern should maintain correct MRO ordering."""
        ref = collections.OrderedDict()
        cache = MRUCache(maxsize=maxsize)
        
        # Insert initial items
        for i in range(5):
            cache[i] = i
            ref[i] = i
        
        if len(ref) > maxsize:
            oldest_key = next(iter(ref))
            del ref[oldest_key]
        
        # Access pattern: access some items multiple times
        accesses = [1, 2, 0, 4, 3, 1, 2]
        for k in accesses:
            if k in cache:
                _ = cache[k]
                ref.move_to_end(k)
            
            if len(ref) > maxsize:
                oldest_key = next(iter(ref))
                del ref[oldest_key]
            
            expected_order = list(ref.keys())
            actual_order = list(cache._MRUCache__order.keys())
            assert expected_order == actual_order, \
                f"After access {k}: expected {expected_order}, got {actual_order}"

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_reference_eviction_sequence(self, maxsize):
        """Eviction sequence should match reference."""
        ref = collections.OrderedDict()
        cache = MRUCache(maxsize=maxsize)
        
        insertions = [1, 2, 3, 4, 5, 6]
        for i in insertions:
            cache[i] = i
            ref[i] = i
            
            if len(ref) > maxsize:
                oldest_key = next(iter(ref))
                del ref[oldest_key]
                
                # Verify what was evicted
                if oldest_key not in cache:
                    pass  # Expected eviction
                else:
                    pytest.fail(f"Key {oldest_key} was not evicted but still in cache")

    @pytest.mark.parametrize("maxsize", [1, 2])
    def test_reference_popitem_sequence(self, maxsize):
        """popitem sequence should return items in MRO order."""
        ref = collections.OrderedDict()
        cache = MRUCache(maxsize=maxsize)
        
        # Build up cache
        for i in range(5):
            cache[i] = i
            ref[i] = i
        
        if len(ref) > maxsize:
            while len(ref) > maxsize:
                oldest_key = next(iter(ref))
                del ref[oldest_key]
        
        # Pop items and verify order
        popped_keys = []
        expected_keys = list(ref.keys())
        
        while ref:
            key, _ = cache.popitem()
            popped_keys.append(key)
            if key in ref:
                pytest.fail(f"Key {key} was popped but still in reference")
            try:
                del ref[key]
            except KeyError:
                pass
        
        assert popped_keys == expected_keys[::-1], \
            f"Expected reverse order {expected_keys[::-1]}, got {popped_keys}"


class TestMRUCacheEdgeCases:
    """Test edge cases and unusual scenarios."""

    def test_same_key_multiple_accesses(self):
        """Multiple accesses of same key should keep it at end."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['a']  # Move to end
        _ = cache['a']  # Still at end
        keys = list(cache._MRUCache__order.keys())
        assert keys == ['b', 'c', 'a']

    def test_overwrite_then_access(self):
        """Overwrite then access should update both value and order."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['a'] = 10  # Overwrite
        _ = cache['a']   # Access
        keys = list(cache._MRUCache__order.keys())
        assert keys == ['b', 'c', 'a']
        assert cache['a'] == 10

    def test_many_operations_no_crash(self):
        """Many operations should not cause crashes."""
        cache = MRUCache(maxsize=10)
        for i in range(100):
            cache[i % 10] = i
            if i % 7 == 0:
                _ = cache.get(i % 10)
            if i % 11 == 0:
                del cache[i % 10]
        
        assert isinstance(cache, MRUCache)
        assert len(cache) <= 10

    def test_get_nonexistent_doesnt_add(self):
        """Getting a non-existent key should not add it to cache."""
        cache = MRUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        _ = cache.get('nonexistent', 'default')
        keys = list(cache._MRUCache__order.keys())
        assert keys == ['a', 'b']
        assert 'nonexistent' not in cache


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
