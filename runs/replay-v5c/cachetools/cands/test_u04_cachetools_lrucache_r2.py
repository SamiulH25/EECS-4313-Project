from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings
from hypothesis.strategies import integers, lists
from cachetools import LRUCache


class TestLRUCacheRiskPoints:
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_getitem_updates_recency_at_boundary(self, maxsize):
        """Test that getitem updates recency when cache is at boundary size."""
        cache = LRUCache(maxsize=maxsize)
        # Fill cache to capacity
        for i in range(maxsize):
            cache[i] = i
        assert len(cache) == maxsize
        # Access last inserted item - should move it to end (no eviction)
        last_key = list(cache.keys())[-1]
        cache[last_key] = last_key * 10
        # Check order after access
        expected_keys = [list(range(maxsize))[i] if i != last_key else last_key 
                        for i in range(maxsize)]
        expected_keys.remove(last_key)
        expected_keys.append(last_key)
        actual_keys = list(cache.keys())
        assert actual_keys == expected_keys, f"Expected {expected_keys}, got {actual_keys}"

    @pytest.mark.parametrize("maxsize", [1, 2, 5])
    def test_delete_and_update_at_boundary(self, maxsize):
        """Test delete and update behavior at boundary."""
        cache = LRUCache(maxsize=maxsize)
        # Insert items up to boundary
        for i in range(maxsize):
            cache[i] = i
        # Delete one item
        del cache[0]
        assert 0 not in cache
        # Update a different item - should not cause eviction since we're below maxsize
        cache[maxsize-1] = (maxsize-1) * 10
        # All remaining items should still be present
        assert all(i in cache for i in range(1, maxsize))
        # Order should reflect the update
        keys_list = list(cache.keys())
        assert maxsize-1 in keys_list

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_contains_agrees_with_getitem_at_boundary(self, maxsize):
        """Test that 'in' operator agrees with getitem at boundary."""
        cache = LRUCache(maxsize=maxsize)
        # Fill cache
        for i in range(maxsize):
            cache[i] = i
        # Test contains vs getitem for each key
        for i in range(maxsize):
            try:
                cache[i]
                reachable = True
            except KeyError:
                reachable = False
            assert (i in cache) == reachable, f"Key {i}: in={i in cache}, reachable={reachable}"
        # Test non-existent key
        nonexistent = maxsize + 1
        try:
            cache[nonexistent]
            reachable = True
        except KeyError:
            reachable = False
        assert (nonexistent in cache) == reachable

    @given(keys=lists(integers(min_value=0, max_value=9), min_size=1, max_size=10))
    @settings(max_examples=50)
    def test_cross_method_consistency_random_ops(self, keys):
        """Cross-method consistency with random operations."""
        cache = LRUCache(maxsize=10)
        ref = {}
        ref_order = []
        
        for k in keys:
            v = k * 10
            cache[k] = v
            ref[k] = v
            ref_order.append(k)
            
            # Verify state matches reference
            assert len(cache) == len(ref)
            for rk in ref:
                assert cache.get(rk) == ref[rk], f"Mismatch at key {rk}"
                
            # Test popitem
            if len(cache) > 0:
                pkey, pval = cache.popitem()
                assert pkey in ref
                assert pval == ref[pkey]
                del ref[pkey]
                assert pkey not in cache
                
                # Rebuild ref_order without popped key
                ref_order = [k for k in ref_order if k != pkey]
                assert list(cache.keys()) == sorted(ref_order)

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_popitem_on_empty_raises_correctly(self, maxsize):
        """Test that popitem on empty cache raises correct exception."""
        cache = LRUCache(maxsize=maxsize)
        with pytest.raises(KeyError) as excinfo:
            cache.popitem()
        assert "empty" in str(excinfo.value).lower() or "LRUCache" in str(excinfo.value)

    @pytest.mark.parametrize("maxsize", [1, 2, 5])
    def test_popitem_returns_lru_pair(self, maxsize):
        """Test that popitem returns the least recently used pair."""
        cache = LRUCache(maxsize=maxsize)
        # Insert items in order
        for i in range(maxsize):
            cache[i] = i
        
        # Pop first (should be LRU)
        pkey, pval = cache.popitem()
        assert pkey == 0
        assert pval == 0
        
        # Next pop should be old #1
        pkey, pval = cache.popitem()
        assert pkey == 1
        assert pval == 1

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_init_and_empty(self, maxsize):
        """Test initialization and empty cache behavior."""
        cache = LRUCache(maxsize=maxsize)
        assert len(cache) == 0
        assert cache.maxsize == maxsize
        assert cache.currsize() == 0
        for k in cache:
            pass  # Should not raise

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_update_moves_to_end(self, maxsize):
        """Test that __update moves key to end of LRU order."""
        cache = LRUCache(maxsize=maxsize)
        # Fill cache
        for i in range(maxsize):
            cache[i] = i
        # Get keys before update
        before_keys = list(cache.keys())
        # Update middle element
        mid_key = maxsize // 2
        cache[mid_key] = mid_key * 10
        # Mid key should now be at end
        after_keys = list(cache.keys())
        assert after_keys[-1] == mid_key
        assert before_keys.index(mid_key) < after_keys.index(mid_key)

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_setitem_at_boundary_evicts_lru(self, maxsize):
        """Test that setitem at boundary evicts LRU correctly."""
        cache = LRUCache(maxsize=maxsize)
        # Fill cache completely
        for i in range(maxsize):
            cache[i] = i
        # Set new value beyond capacity
        cache[maxsize] = maxsize * 10
        # First item (LRU) should be evicted
        assert 0 not in cache
        # All other items should remain
        assert all(i in cache for i in range(1, maxsize+1))
        # New item should be at end
        keys_list = list(cache.keys())
        assert maxsize in keys_list

    @given(items=lists(integers(min_value=-5, max_value=10), min_size=1, max_size=15))
    @settings(max_examples=100)
    def test_differential_model_based_random_sequence(self, items):
        """Differential test comparing LRUCache against reference model."""
        cache = LRUCache(maxsize=10)
        ref = {}
        ref_order = []
        sentinel = object()
        
        for op, arg in enumerate(items):
            if op % 4 == 0:
                # Get operation
                result = cache.get(arg, sentinel)
                ref_result = ref.get(arg, sentinel)
                assert result == ref_result, f"Get mismatch at {arg}: cache={result}, ref={ref_result}"
            elif op % 4 == 1:
                # Set operation
                cache[arg] = arg * 10
                ref[arg] = arg * 10
                ref_order.append(arg)
            elif op % 4 == 2:
                # Contains check
                in_cache = arg in cache
                in_ref = arg in ref
                assert in_cache == in_ref, f"Contains mismatch at {arg}"
            elif op % 4 == 3:
                # Delete operation (only if exists)
                if arg in cache:
                    del cache[arg]
                    del ref[arg]
                    if arg in ref_order:
                        ref_order.remove(arg)
            
            # State consistency check
            for rk in ref:
                assert cache.get(rk) == ref[rk], f"State mismatch at key {rk}"
            assert len(cache) == len(ref)

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_basic_set_get_with_lru_order(self, maxsize):
        """Basic set/get with LRU ordering verification."""
        cache = LRUCache(maxsize=maxsize)
        # Set initial items
        for i in range(maxsize):
            cache[i] = i * 2
        
        # Verify all set correctly
        for i in range(maxsize):
            assert cache[i] == i * 2
        
        # Access some items to change recency
        cache[1] = 1 * 20
        cache[2] = 2 * 20
        
        # Verify updated values
        assert cache[1] == 1 * 20
        assert cache[2] == 2 * 20
        
        # Verify other items unchanged
        for i in range(maxsize):
            if i != 1 and i != 2:
                assert cache[i] == i * 2
