"""Tests for LFUCache focusing on risk points not yet covered."""
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import Counter

from cachetools import LFUCache


class TestLFUCacheRiskPoints:
    """Tests targeting specific risk points in LFUCache implementation."""

    def test_setitem_new_item_counter_starts_at_one(self):
        """L186: New items should start with counter value 1, not -1 or 0."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert '_counter' in dir(cache) and 'a' in cache._counter
        assert cache._counter['a'] == 1

    def test_setitem_existing_item_counter_increments(self):
        """L186: Existing items accessed via setitem should increment counter."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['a'] = 2
        assert '_counter' in dir(cache) and 'a' in cache._counter
        assert cache._counter['a'] == 2

    def test_getitem_on_missing_key_does_not_add_to_cache_or_counter(self):
        """L180-181: Accessing missing key should raise KeyError and not touch counter."""
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            cache['nonexistent']
        # Counter should be empty
        assert len(cache._counter) == 0

    def test_getitem_on_existing_key_increments_counter_by_exactly_one(self):
        """L181: Each getitem should increment counter by exactly one."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        initial_count = cache._counter['a']
        cache['a']  # First access
        assert cache._counter['a'] == initial_count + 1
        cache['a']  # Second access
        assert cache._counter['a'] == initial_count + 2

    def test_delitem_removes_from_counter(self):
        """L190: delitem should remove key from counter."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        del cache['a']
        assert 'a' not in cache._counter
        assert 'b' in cache._counter

    def test_popitem_returns_least_frequent(self):
        """L195: popitem should return the least frequently used item."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access b twice more to make it most frequent
        cache['b']
        cache['b']
        # Pop should return a (count 1), then c (count 1), then b (count 3)
        key1, val1 = cache.popitem()
        assert key1 == 'a', f"Expected 'a', got '{key1}'"
        key2, val2 = cache.popitem()
        assert key2 == 'c', f"Expected 'c', got '{key2}'"
        key3, val3 = cache.popitem()
        assert key3 == 'b', f"Expected 'b', got '{key3}'"

    def test_popitem_with_all_same_frequency_returns_any(self):
        """When all items have same frequency, any can be returned."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        keys = [cache.popitem()[0] for _ in range(3)]
        assert set(keys) == {'a', 'b', 'c'}

    def test_popitem_empty_cache_raises_keyerror(self):
        """L197: popitem on empty cache should raise KeyError."""
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_mixed_accesses_and_eviction(self):
        """Test complex scenario with mixed accesses and eviction."""
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Cache is full, accessing 'a' should not evict since we're just reading
        cache['a']
        cache['d'] = 4  # Should evict least frequent (b or c, both count 1)
        
        # After adding d, we have a(1), b(1), c(1), d(1) -> one gets evicted
        # Then accessing a again
        cache['a']
        # Now a(2), b(1), c(1), d(1) -> next eviction should be among b,c,d
        
        # The remaining items after popping should maintain correct counts
        assert cache._counter['a'] == 2

    def test_setitem_decrements_counter_for_new_items_is_wrong_behavior(self):
        """Verify that new items don't get negative counter values."""
        cache = LFUCache(maxsize=5)
        cache['x'] = 10
        # This would fail if __setitem__ does -= 1 on new items
        assert cache._counter['x'] == 1, "New item counter should be 1, not decremented"

    def test_getitem_does_not_affect_counter_when_key_not_in_cache(self):
        """Boundary: key in self check should prevent counter modification for missing keys."""
        cache = LFUCache(maxsize=5)
        try:
            cache['missing']
            assert False, "Should have raised KeyError"
        except KeyError:
            pass
        # Counter should remain unchanged/empty
        assert len(cache._counter) == 0

    def test_counter_consistency_after_many_operations(self):
        """Differential test: counter values should match actual access patterns."""
        cache = LFUCache(maxsize=10)
        
        # Insert some items
        for i in range(5):
            cache[i] = i * 10
        
        # Access pattern: a, b, c, a, d, a, e, a
        for _ in range(2):
            cache[0]
        for _ in range(3):
            cache[1]
        for _ in range(2):
            cache[2]
        for _ in range(1):
            cache[3]
        for _ in range(1):
            cache[4]
        
        # Expected counts based on operations
        expected_counts = {
            0: 3,  # inserted once + accessed 2 times
            1: 4,  # inserted once + accessed 3 times
            2: 3,  # inserted once + accessed 2 times
            3: 2,  # inserted once + accessed 1 time
            4: 2,  # inserted once + accessed 1 time
        }
        
        for key, expected in expected_counts.items():
            assert cache._counter[key] == expected, \
                f"Key {key}: expected count {expected}, got {cache._counter[key]}"


@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=20))
def test_lfu_random_sequence_of_operations(seq):
    """Hypothesis test: random sequence of get/set/del operations."""
    cache = LFUCache(maxsize=5)
    
    # Reference model using dict and manual tracking
    ref_data = {}
    ref_counter = Counter()
    
    for op in seq:
        if op == 'get':
            if op in cache:
                cache[op]  # Increment counter
                ref_counter[op] += 1
            else:
                try:
                    cache[op]
                    assert False, "Key should not exist"
                except KeyError:
                    pass
        elif op == 'set':
            cache[op] = op * 10
            ref_counter[op] = 1
            ref_data[op] = op * 10
        elif op == 'del':
            if op in cache:
                del cache[op]
                del ref_data[op]
                if op in ref_counter:
                    del ref_counter[op]
        
        # Verify consistency at each step
        assert len(cache) == len(ref_data)
        for k in cache:
            assert cache[k] == ref_data.get(k)
            assert cache._counter[k] == ref_counter.get(k, 0)


@given(st.lists(st.text(alphabet=st.characters(exclude_characters=''), min_size=1, max_size=3), max_size=15))
def test_lfu_string_keys_random_ops(strings):
    """Hypothesis test with string keys."""
    cache = LFUCache(maxsize=3)
    
    ref_data = {}
    ref_counter = Counter()
    
    for s in strings:
        # Set operation
        cache[s] = len(s)
        ref_counter[s] = 1
        ref_data[s] = len(s)
        
        # Get operation
        cache[s]
        ref_counter[s] += 1
    
    # Verify final state
    for key in cache:
        assert cache[key] == ref_data[key]
        assert cache._counter[key] == ref_counter[key]
    
    # Test popitem returns least frequent
    while len(cache) > 0:
        popped = cache.popitem()
        assert popped[1] == ref_data[popped[0]]
        assert popped[0] in ref_counter
        del ref_data[popped[0]]
        del ref_counter[popped[0]]