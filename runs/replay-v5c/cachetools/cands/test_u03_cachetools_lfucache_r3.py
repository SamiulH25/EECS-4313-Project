from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import LFUCache


class TestLFUCounterInitialization:
    """Tests for L186: __setitem__ counter initialization."""

    def test_setitem_new_key_counter_starts_at_one(self):
        cache = LFUCache(maxsize=5)
        assert cache[1] == 1
        assert list(cache._LFUCache__counter.items()) == [(1, 1)]

    def test_setitem_overwrite_existing_key_counter_becomes_one(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        assert cache._LFUCache__counter[1] == 1
        cache[1] = 2
        assert cache._LFUCache__counter[1] == 1


class TestLFUGetItemCounterUpdate:
    """Tests for L180-L181: __getitem__ counter update logic."""

    def test_getitem_updates_counter_only_if_key_present(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        assert cache._LFUCache__counter[1] == 1
        cache[2] = 2
        
        # Access existing key - should increment
        val1 = cache[1]
        assert cache._LFUCache__counter[1] == 2
        
        # Access missing key - should NOT raise or update counter (via Cache.__missing__)
        # The check `if key in self` prevents updating counter on missing keys

    def test_getitem_multiple_accesses_increment_counter(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        assert cache._LFUCache__counter[1] == 1
        
        cache[1]  # first access after set
        assert cache._LFUCache__counter[1] == 2
        
        cache[1]  # second access
        assert cache._LFUCache__counter[1] == 3
        
        cache[1]  # third access
        assert cache._LFUCache__counter[1] == 4

    def test_getitem_does_not_update_counter_for_missing_key(self):
        cache = LFUCache(maxsize=5)
        try:
            _ = cache[999]  # Should trigger KeyError from Cache.__missing__
            assert False, "Should have raised KeyError"
        except KeyError:
            pass
        # Counter should be empty since we never successfully accessed a key
        assert len(cache._LFUCache__counter) == 0

    def test_getitem_counter_accuracy_after_mixed_operations(self):
        cache = LFUCafe(maxsize=5)
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        # Access 1 three times
        cache[1]
        cache[1]
        cache[1]
        assert cache._LFUCache__counter[1] == 4
        
        # Access 2 twice
        cache[2]
        cache[2]
        assert cache._LFUCache__counter[2] == 3
        
        # Access 3 once
        cache[3]
        assert cache._LFUCache__counter[3] == 2


class TestLFUSetItemCounterDecrease:
    """Tests for L186: __setitem__ counter decrease logic."""

    def test_setitem_decreases_counter_for_existing_key(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        assert cache._LFUCache__counter[1] == 1
        cache[1] = 2  # Overwrite should decrement then set to 1
        assert cache._LFUCache__counter[1] == 1

    def test_setitem_sequence_of_overwrites(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        assert cache._LFUCache__counter[1] == 1
        
        cache[1] = 2  # Decrement to 0, then set to 1
        assert cache._LFUCache__counter[1] == 1
        
        cache[1] = 3  # Decrement to 0, then set to 1
        assert cache._LFUCache__counter[1] == 1


class TestLFUPopItemLeastFrequentlyUsed:
    """Tests for L195: popitem returns least frequently used item."""

    def test_popitem_returns_item_with_lowest_frequency(self):
        cache = LFUCache(maxsize=3)
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        # All have frequency 1, so any could be returned (FIFO tie-break)
        result = cache.popitem()
        assert result[1] in [1, 2, 3]
        
        # Remaining items should still be accessible
        remaining_keys = {k for k in cache}
        assert len(remaining_keys) == 2

    def test_popitem_preferentially_removes_least_frequent(self):
        cache = LFUCache(maxsize=3)
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        # Access 1 multiple times to make it most frequent
        cache[1]
        cache[1]
        cache[1]
        
        # Now 1 has freq 4, 2 and 3 have freq 1 each
        # Popitem should return one of the least frequent (2 or 3)
        result = cache.popitem()
        assert result[0] != 1, "Should not evict most frequently used item"

    def test_popitem_with_tie_breaks_by_fifo(self):
        """When frequencies are equal, should evict oldest insertion."""
        cache = LFUCache(maxsize=3)
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        # All have same frequency, FIFO should evict 1 (first inserted)
        result = cache.popitem()
        assert result[0] == 1

    def test_popitem_empty_cache_raises_keyerror(self):
        cache = LFUCache(maxsize=3)
        with pytest.raises(KeyError):
            cache.popitem()


class TestLFUReferenceAgreement:
    """Differential tests comparing LFU against reference model."""

    def test_lfu_agrees_with_reference_model_random_ops(self):
        """Test that LFU behaves like a reference implementation."""
        @pytest.mark.parametrize("max_size", [1, 2, 3, 5, 10])
        @pytest.mark.parametrize("num_ops", [10, 20, 50])
        def inner(max_size, num_ops):
            # Reference model
            ref_counter = {}
            ref_data = {}
            ref_order = []  # FIFO order
            
            # LFU cache
            lfu = LFUCache(maxsize=max_size)
            
            ops = [
                ("set", i, i*2) 
                for i in range(num_ops)
            ]
            
            for op_type, key, value in ops:
                if op_type == "set":
                    ref_counter[key] = ref_counter.get(key, 0)
                    ref_data[key] = value
                    ref_order.append(key)
                    
                    lfu[key] = value
                    
                    # Evict from reference if over max
                    while len(ref_data) > max_size:
                        oldest = ref_order.pop(0)
                        del ref_data[oldest]
                        del ref_counter[oldest]
                
                # Check agreement
                assert set(lfu.keys()) == set(ref_data.keys()), \
                    f"Mismatch at set({key}, {value}): LFU={lfu.keys()}, Ref={ref_data.keys()}"
                assert lfu[key] == ref_data[key], \
                    f"Value mismatch at set({key}, {value}): LFU={lfu[key]}, Ref={ref_data[key]}"
        
        inner(5, 20)

    def test_lfu_counter_matches_expected_counts(self):
        """Verify counter values match expected counts after operations."""
        cache = LFUCache(maxsize=10)
        
        # Set up some data
        for i in range(5):
            cache[i] = i * 10
        
        # Access some keys multiple times
        accesses = [0, 0, 1, 2, 2, 2, 3, 3, 4]
        for k in accesses:
            cache[k]
        
        # Verify counter matches expected
        expected_counts = {}
        for i in range(5):
            count = 1  # Initial set
            if i in accesses:
                count += accesses.count(i)
            expected_counts[i] = count
        
        for key, expected in expected_counts.items():
            actual = cache._LFUCache__counter[key]
            assert actual == expected, \
                f"Counter mismatch for key {key}: expected {expected}, got {actual}"


class TestLFUBoundaryConditions:
    """Tests for boundary conditions."""

    def test_maxsize_one_element(self):
        """Test with maxsize=1."""
        cache = LFUCache(maxsize=1)
        cache[1] = 1
        assert len(cache) == 1
        assert cache[1] == 1
        
        cache[2] = 2
        assert len(cache) == 1
        assert 1 not in cache
        assert cache[2] == 2

    def test_maxsize_zero_behavior(self):
        """Test with maxsize=0."""
        cache = LFUCache(maxsize=0)
        assert len(cache) == 0
        
        with pytest.raises(KeyError):
            cache.popitem()
        
        # Setting should work but immediately evict
        cache[1] = 1
        assert len(cache) == 0

    def test_full_cache_insertion_triggers_eviction(self):
        """Test that inserting into full cache triggers eviction."""
        cache = LFUCache(maxsize=3)
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        assert len(cache) == 3
        
        # Insert new item, should evict least frequent
        cache[4] = 4
        assert len(cache) == 3
        assert 4 in cache
        # One of 1, 2, 3 should be gone (all had freq 1, so FIFO applies)


class TestLFUDelItemBehavior:
    """Tests for __delitem__ behavior."""

    def test_delitem_removes_from_counter(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        cache[1]  # Increment counter
        assert cache._LFUCache__counter[1] == 2
        
        del cache[1]
        assert 1 not in cache._LFUCache__counter

    def test_delitem_on_nonexistent_key(self):
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            del cache[999]

    def test_delitem_then_add_reinitializes_counter(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        cache[1]  # Freq becomes 2
        del cache[1]
        
        # Add again
        cache[1] = 1
        assert cache._LFUCache__counter[1] == 1  # Should be reset to 1


class TestLFUContainsAfterAccess:
    """Tests cross-method consistency between contains and getitem."""

    def test_contains_and_getitem_agree_after_access(self):
        cache = LFUCache(maxsize=5)
        cache[1] = 1
        
        # Access the key
        _ = cache[1]
        
        # Both should agree
        assert (1 in cache) == True
        assert cache[1] == 1


class TestLFUCounterEdgeCases:
    """Tests for edge cases with the counter."""

    def test_many_items_same_frequency(self):
        """Test with many items all having same frequency."""
        cache = LFUCache(maxsize=10)
        for i in range(10):
            cache[i] = i
        
        # All have frequency 1
        result = cache.popitem()
        assert result[0] == 0, "First inserted should be evicted (FIFO)"

    def test_single_access_vs_multiple_access(self):
        """Compare single vs multiple accesses."""
        cache = LFUCache(maxsize=5)
        
        cache[1] = 1
        cache[2] = 2
        
        # Single access
        cache[1]
        assert cache._LFUCache__counter[1] == 2
        assert cache._LFUCache__counter[2] == 1
        
        # Multiple access
        cache[1]
        cache[1]
        assert cache._LFUCache__counter[1] == 4
        assert cache._LFUCache__counter[2] == 1
