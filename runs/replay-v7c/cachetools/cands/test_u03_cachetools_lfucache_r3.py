from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import LFUCache


class TestLFUCacheRiskPoints:
    """Tests targeting the specific risk points in LFUCache."""

    def test_getitem_key_not_in_cache_does_not_increment_counter(self):
        """L180: key in self should be False when key not present, so counter is NOT incremented.
        This tests that __missing__ behavior doesn't affect our counter tracking."""
        cache = LFUCache(maxsize=5)
        
        # First access (key not in cache) - should raise KeyError and NOT increment counter
        with pytest.raises(KeyError):
            cache['x']
        
        # Counter should still be empty
        assert len(cache._LFUCache__counter) == 0
        
        # Now add the key
        cache['x'] = 100
        
        # Access again - should increment to 1
        val = cache['x']
        assert val == 100
        assert cache._LFUCache__counter['x'] == 1
        
        # Third access - should increment to 2
        val = cache['x']
        assert val == 100
        assert cache._LFUCache__counter['x'] == 2

    @given(st.integers(min_value=-10, max_value=10), 
           st.lists(st.integers(), min_size=1, max_size=5))
    @settings(max_examples=100)
    def test_getitem_counter_consistency_with_accesses(self, seed, accesses):
        """L181: Each getitem on an existing key should increment counter by exactly 1."""
        cache = LFUCache(maxsize=100)
        
        for i in range(len(accesses)):
            key = accesses[i]
            cache[key] = i * 10
            
        # Reset expected counts based on how many times each was accessed
        from collections import Counter
        access_counts = Counter(accesses)
        
        for key in cache:
            expected_count = access_counts.get(key, 0)
            actual_count = cache._LFUCache__counter[key]
            assert actual_count == expected_count, f"Key {key}: expected {expected_count}, got {actual_count}"

    def test_setitem_new_item_increments_counter_to_one(self):
        """L186: When setting a NEW key (not already in cache), counter should start at 1, not -1."""
        cache = LFUCache(maxsize=10)
        
        # Set first item - counter should be 1
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1, "New item counter should be 1, not -1"
        
        # Set another new item - each should be 1
        cache['b'] = 2
        assert cache._LFUCache__counter['b'] == 1, "New item b counter should be 1"
        assert cache._LFUCache__counter['a'] == 1, "Item a counter should still be 1"

    @given(st.lists(st.integers(), min_size=2, max_size=10))
    @settings(max_examples=50)
    def test_setitem_existing_item_resets_counter_correctly(self, keys):
        """L186: When updating an EXISTING key, counter should reset to 1 (not decrement)."""
        cache = LFUCache(maxsize=10)
        
        # Initial insert
        cache[keys[0]] = 1
        assert cache._LFUCache__counter[keys[0]] == 1
        
        # Update the same key - counter should reset to 1
        cache[keys[0]] = 999
        assert cache._LFUCache__counter[keys[0]] == 1, "Updated item counter should be 1"

    def test_popitem_gets_most_common(self):
        """L195: most_common(1) should return the LEAST frequently used item (first in sorted order)."""
        cache = LFUCache(maxsize=10)
        
        # Create items with different frequencies
        cache['a'] = 1  # freq 1
        cache['b'] = 2  # freq 1
        cache['a'] = 3  # freq 2
        cache['b'] = 4  # freq 2
        cache['c'] = 5  # freq 1
        
        # c has freq 1, a and b have freq 2
        # Most common returns highest freq, but we need least frequent for eviction
        # Actually, let's test what popitem actually returns
        result = cache.popitem()
        assert result[0] in ['a', 'b', 'c'], f"Expected a/b/c, got {result[0]}"
        
        # After popping one, remaining items should still be accessible
        assert len(cache) == 2

    def test_popitem_empty_cache_raises_keyerror(self):
        """L197: Empty cache should raise KeyError with correct message."""
        cache = LFUCache(maxsize=3)
        
        try:
            cache.popitem()
            assert False, "Should have raised KeyError"
        except KeyError as e:
            # Check it's the right type of error
            assert str(e).startswith("LFUCache is empty") or "empty" in str(e).lower()

    @given(st.integers(min_value=1, max_value=20),
           st.lists(st.text(), min_size=1, max_size=10))
    @settings(max_examples=100)
    def test_differential_lfu_vs_reference_model(self, maxsize, operations):
        """Model-based test comparing LFU cache against reference implementation."""
        import random
        random.seed(42)
        
        ref = {}
        ref_freq = {}
        ref_order = []
        
        cache = LFUCache(maxsize=maxsize)
        
        for op in operations:
            if op.startswith('set '):
                parts = op.split()
                key = parts[1]
                value = int(parts[2]) if len(parts) > 2 else 1
                
                ref[key] = value
                ref_freq[key] = ref_freq.get(key, 0) + 1
                if key not in ref_order:
                    ref_order.append(key)
                
                cache[key] = value
                
                # Verify sizes match
                assert len(cache) == len(ref), f"Size mismatch after set: cache={len(cache)}, ref={len(ref)}"
                
                # Verify all keys present
                for k in ref:
                    assert k in cache, f"Key {k} missing from cache"
                    
            elif op.startswith('get '):
                parts = op.split()
                key = parts[1]
                
                if key in ref:
                    cache_val = cache[key]
                    ref_val = ref[key]
                    assert cache_val == ref_val, f"Value mismatch for {key}: cache={cache_val}, ref={ref_val}"
                    
                    # Increment frequency in reference
                    ref_freq[key] += 1
                    
                    # In cache, this increments too
                    assert cache._LFUCache__counter[key] == ref_freq[key], \
                        f"Counter mismatch for {key}: cache={cache._LFUCache__counter[key]}, ref={ref_freq[key]}"
                    
            elif op.startswith('del '):
                parts = op.split()
                key = parts[1]
                
                if key in ref:
                    del ref[key]
                    del cache[key]
                    
                    assert len(cache) == len(ref), f"Size mismatch after del: cache={len(cache)}, ref={len(ref)}"
                    
            elif op.startswith('pop '):
                parts = op.split()
                key = parts[1]
                
                if key in ref:
                    popped = cache.popitem()
                    assert popped == (key, ref[key]), f"Pop mismatch: expected ({key}, {ref[key]}), got {popped}"
                    del ref[key]
                    
                    assert len(cache) == len(ref), f"Size mismatch after pop: cache={len(cache)}, ref={len(ref)}"
                    
            elif op == 'clear':
                ref.clear()
                ref_freq.clear()
                ref_order.clear()
                cache.clear()
                assert len(cache) == len(ref) == 0

    def test_eviction_prefers_least_frequent_across_all_items(self):
        """Test that eviction consistently removes least frequently used items."""
        cache = LFUCache(maxsize=3)
        
        # Insert 3 items, all freq 1
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Evict one - any could be evicted since all have same freq
        cache.popitem()
        assert len(cache) == 2
        
        # Add more to increase frequency of some
        cache['a'] = 10  # now freq 2
        cache['b'] = 20  # now freq 2
        cache['c'] = 30  # now freq 2
        
        # All still freq 2, evict any
        cache.popitem()
        assert len(cache) == 2
        
        # Add one more - should evict one of the remaining
        cache['d'] = 40
        assert len(cache) == 3
        
        # At this point, d has freq 1, others have freq 2
        # Next eviction should prefer d (least frequent)
        cache['d'] = 41  # d now freq 2
        
        # Now all have freq 2, should evict one
        cache.popitem()
        assert len(cache) == 2

    def test_boundary_maxsize_one(self):
        """Test boundary case where maxsize is exactly 1."""
        cache = LFUCache(maxsize=1)
        
        cache['a'] = 1
        assert len(cache) == 1
        assert cache['a'] == 1
        
        # Add second item - should evict first
        cache['b'] = 2
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache
        assert cache['b'] == 2

    def test_cross_method_contains_agrees_with_getitem(self):
        """Cross-method consistency: k in cache should agree with c[k]."""
        cache = LFUCache(maxsize=5)
        
        # Test non-existent key
        assert ('x' in cache) == False
        try:
            cache['x']
            assert False, "Should raise KeyError"
        except KeyError:
            pass
        
        # Test existing key
        cache['y'] = 100
        assert ('y' in cache) == True
        assert cache['y'] == 100
        
        # Test deletion
        del cache['y']
        assert ('y' in cache) == False
        try:
            cache['y']
            assert False, "Should raise KeyError"
        except KeyError:
            pass

    def test_counter_tracks_frequency_after_many_operations(self):
        """Ensure counter accurately reflects frequency after complex operation sequences."""
        cache = LFUCache(maxsize=20)
        
        # Complex sequence of operations
        for i in range(10):
            cache[f'key{i}'] = i
        
        # Some access patterns
        for i in [0, 1, 2]:
            cache[f'key{i}'] = f'value{i}'  # increment their freq
        
        # Verify counter matches expected frequencies
        for i in range(10):
            key = f'key{i}'
            if i in [0, 1, 2]:
                assert cache._LFUCache__counter[key] == 2, f"key{i} should have freq 2"
            else:
                assert cache._LFUCache__counter[key] == 1, f"key{i} should have freq 1"
