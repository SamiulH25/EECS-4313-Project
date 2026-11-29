from cachetools import *  # noqa: F401,F403
import pytest
from collections import OrderedDict
from cachetools import MRUCache


class TestMRUOrdering:
    """Tests focusing on the ordering behavior of MRUCache."""

    def test_getitem_updates_order_for_existing_key(self):
        """Accessing an existing key should move it to most recently used position."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        # Get 'a' - this should move it to MRO position (beginning of order)
        cache['a']
        
        # After getting 'a', it should be at the beginning (most recent)
        # So popitem() should return 'a', not 'b'
        key, value = cache.popitem()
        assert key == 'a', f"Expected 'a' to be popped first (MRO), got '{key}'"
        assert value == 1

    def test_setitem_updates_order_at_end(self):
        """Setting a new key should place it at the most recently used position."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # This should be at MRO position
        
        # Popitem should return 'c' as it's the most recently used
        key, value = cache.popitem()
        assert key == 'c', f"Expected 'c' to be popped first (MRO), got '{key}'"
        assert value == 3

    def test_getitem_does_not_update_order_when_missing(self):
        """Getting a missing key should raise KeyError and NOT update any order."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        
        with pytest.raises(KeyError):
            cache['c']
        
        # Order should still have 'a' then 'b'
        key, value = cache.popitem()
        assert key == 'b', f"Expected 'b' to be popped first (MRO), got '{key}'"
        assert value == 2

    def test_popitem_removes_from_order(self):
        """popitem should remove the item from __order dict."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        cache.popitem()  # Remove 'c'
        
        # 'c' should no longer be in the cache
        assert 'c' not in cache
        # Remaining items should maintain their relative order
        key, value = cache.popitem()
        assert key == 'b'
        assert value == 2


class TestMRUUpdateMethod:
    """Tests for the __update method which moves keys to MRO position."""

    def test_update_moves_key_to_beginning_of_order(self):
        """__update should move a key to the beginning (first element) of __order."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Get internal reference to __order
        order_before = list(cache._MRUCache__order.keys())
        assert order_before == ['a', 'b', 'c']
        
        # Call __update on 'b'
        cache._MRUCache__update('b')
        
        # 'b' should now be at the beginning
        order_after = list(cache._MRUCache__order.keys())
        assert order_after[0] == 'b', f"Expected 'b' at beginning, got {order_after}"
        # Other elements shift accordingly
        assert 'a' in order_after
        assert 'c' in order_after

    def test_update_does_nothing_if_key_already_at_beginning(self):
        """If key is already at beginning, __update should not change order."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Move 'a' to beginning (it's already there after insertion)
        cache._MRUCache__update('a')
        
        order = list(cache._MRUCache__order.keys())
        # Order should remain unchanged
        assert order[0] == 'a'
        assert order == ['a', 'b', 'c']

    def test_update_inserts_new_key_at_beginning(self):
        """If key doesn't exist, __update should insert it at the beginning."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        
        # Call __update on 'c' (which doesn't exist yet)
        cache._MRUCache__update('c')
        
        order = list(cache._MRUCache__order.keys())
        # 'c' should be at the beginning
        assert order[0] == 'c', f"Expected 'c' at beginning, got {order}"
        assert len(order) == 3


class TestMRUPopulationAndEviction:
    """Tests for how items are added and evicted."""

    def test_eviction_happens_on_full_cache_write(self):
        """When cache is full, writing should evict based on MRO."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Should evict 'a' (oldest/MRU since nothing accessed)
        
        assert len(cache) == 2
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache

    def test_access_preserves_item_during_eviction(self):
        """Accessing an item before eviction should keep it."""
        cache = MRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']  # Access 'a', making it MRO
        cache['c'] = 3  # Should evict 'b' (not MRO)
        
        assert 'a' in cache
        assert 'b' not in cache
        assert 'c' in cache

    def test_multiple_items_added_same_time_are_ordered_by_insertion(self):
        """Items added without access should be ordered by insertion time."""
        cache = MRUCache(maxsize=5)
        cache['z'] = 1
        cache['y'] = 2
        cache['x'] = 3
        
        # All are equally "old" (MRO), so x should be first (last inserted)
        # Actually, for MRU, last inserted is most recently used
        key, value = cache.popitem()
        assert key == 'x', f"Expected 'x' (most recently inserted) to be popped, got '{key}'"
        
        key, value = cache.popitem()
        assert key == 'y', f"Expected 'y' to be popped, got '{key}'"
        
        key, value = cache.popitem()
        assert key == 'z', f"Expected 'z' to be popped, got '{key}'"


class TestBoundaryConditions:
    """Tests for boundary conditions."""

    def test_maxsize_one_single_item(self):
        """Cache with maxsize=1 can hold exactly one item."""
        cache = MRUCache(maxsize=1)
        cache['a'] = 1
        
        assert len(cache) == 1
        assert 'a' in cache
        
        cache['b'] = 2  # Should evict 'a'
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_maxsize_zero_raises_or_handles_gracefully(self):
        """Cache with maxsize=0 should handle gracefully or raise."""
        cache = MRUCache(maxsize=0)
        # With maxsize=0, nothing should be kept
        cache['a'] = 1
        assert len(cache) == 0
        assert 'a' not in cache

    def test_empty_cache_popitem_raises_keyerror(self):
        """popitem on empty cache should raise KeyError."""
        cache = MRUCache(maxsize=5)
        
        with pytest.raises(KeyError):
            cache.popitem()

    def test_contains_agrees_with_getitem_boundary(self):
        """k in c should agree with try/except c[k] at all times."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        
        # Check existing key
        assert ('a' in cache) == True
        try:
            cache['a']
            reachable = True
        except KeyError:
            reachable = False
        assert reachable == True
        
        # Check non-existing key
        del cache['a']
        assert ('a' in cache) == False
        try:
            cache['a']
            reachable = True
        except KeyError:
            reachable = False
        assert reachable == False


class TestCrossMethodConsistency:
    """Tests ensuring consistency across different methods."""

    def test_len_agrees_with_list_length(self):
        """len(cache) should always equal len(list(cache))."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache.popitem()
        
        assert len(cache) == len(list(cache))
        assert len(cache) == 2

    def test_getitem_and_contains_consistent(self):
        """c.get(k, default) and k in c should be consistent."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        
        # Existing key
        assert cache.get('a', 'default') == 1
        assert 'a' in cache
        
        # Non-existing key
        assert cache.get('b', 'default') == 'default'
        assert 'b' not in cache

    def test_delitem_removes_from_cache(self):
        """del c[k] should remove k from cache."""
        cache = MRUCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        
        del cache['a']
        
        assert 'a' not in cache
        assert 'b' in cache
        assert len(cache) == 1


class TestReferenceModelComparison:
    """Differential tests comparing MRUCache against a reference implementation."""

    @pytest.mark.parametrize("maxsize", [1, 2, 5, 10])
    def test_mru_matches_reference_model(self, maxsize):
        """MRUCache should behave like a reference OrderedDict-based MRU cache."""
        cache = MRUCache(maxsize=maxsize)
        ref = OrderedDict()
        
        operations = [
            ('set', 'a', 1),
            ('set', 'b', 2),
            ('get', 'a'),
            ('set', 'c', 3),
            ('get', 'b'),
            ('set', 'd', 4),
            ('pop'),
            ('get', 'c'),
            ('set', 'e', 5),
        ]
        
        for op in operations:
            if op[0] == 'set':
                key, value = op[1], op[2]
                cache[key] = value
                ref[key] = value
                # Move to front for MRO
                ref.move_to_end(key, last=False)
                
                # Check size constraint
                while len(ref) > maxsize:
                    # Remove oldest (last in our ref, which is least recently used)
                    oldest_key = list(ref.keys())[maxsize - 1]
                    del ref[oldest_key]
                    del cache[oldest_key]
            
            elif op[0] == 'get':
                key = op[1]
                if key in cache:
                    cache[key]  # Update order
                if key in ref:
                    ref[key]  # Update order
                
                # Check size constraint
                while len(ref) > maxsize:
                    oldest_key = list(ref.keys())[maxsize - 1]
                    del ref[oldest_key]
                    del cache[oldest_key]
            
            elif op[0] == 'pop':
                cached_key = None
                ref_key = None
                
                # Find MRO key in cache
                cache_keys = list(cache._MRUCache__order.keys())
                mro_key = cache_keys[0] if cache_keys else None
                cached_key = (mro_key, cache[mro_key]) if mro_key else None
                
                # Find MRO key in ref
                ref_keys = list(ref.keys())
                mro_ref_key = ref_keys[0] if ref_keys else None
                ref_key = (mro_ref_key, ref[mro_ref_key]) if mro_ref_key else None
                
                assert cached_key == ref_key, f"Mismatch at pop: cache={cached_key}, ref={ref_key}"
                
                if cached_key:
                    del cache[cached_key[0]]
                    del ref[cached_key[0]]
