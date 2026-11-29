from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LFUCache


class TestLFUCounterInitialization:
    """Test that counter is initialized correctly on creation."""

    def test_counter_initialized_on_creation(self):
        cache = LFUCache(maxsize=10)
        assert hasattr(cache, '_LFUCache__counter')
        assert len(cache._LFUCache__counter) == 0

    def test_counter_empty_after_init(self):
        cache = LFUCache(maxsize=5)
        # Counter should be empty before any items are added
        assert cache._LFUCache__counter.most_common() == []


class TestSetItemCounterBehavior:
    """Test __setitem__ counter updates at boundaries."""

    def test_setitem_first_item_increments_to_1(self):
        """First setitem should create entry with count 1."""
        cache = LFUCache(maxsize=10)
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1

    def test_setitem_existing_item_resets_count(self):
        """Re-setting an item should reset its count to 1 (not increment)."""
        cache = LFUCache(maxsize=10)
        cache['a'] = 1
        assert cache._LFUCache__counter['a'] == 1
        cache['a'] = 2  # Update value, not access
        assert cache._LFUCache__counter['a'] == 1

    def test_setitem_multiple_items_each_gets_count_1(self):
        """Each new item gets count 1, independent of others."""
        cache = LFUCCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert cache._LFUCache__counter['a'] == 1
        assert cache._LFUCache__counter['b'] == 1
        assert cache._LFUCache__counter['c'] == 1


class TestGetItemCounterBehavior:
    """Test __getitem__ counter increments only when key exists."""

    def test_getitem_existing_key_increments(self):
        """Accessing existing key should increment its counter."""
        cache = LFUCache(maxsize=10)
        cache['a'] = 1
        cache['a']  # Access
        assert cache._LFUCache__counter['a'] == 2

    def test_getitem_multiple_accesses(self):
        """Multiple accesses should increment counter each time."""
        cache = LFUCache(maxsize=10)
        cache['a'] = 1
        cache['a']
        cache['a']
        cache['a']
        assert cache._LFUCache__counter['a'] == 4

    def test_getitem_missing_key_raises_keyerror(self):
        """Getting missing key should raise KeyError and NOT crash."""
        cache = LFUCache(maxsize=10)
        with pytest.raises(KeyError):
            cache['nonexistent']

    def test_getitem_missing_key_does_not_crash(self):
        """Getting missing key should not cause assertion error or unexpected behavior."""
        cache = LFUCache(maxsize=10)
        try:
            cache['missing']
        except KeyError:
            pass  # Expected
        else:
            pytest.fail("Expected KeyError")


class TestPopitemLeastFrequentlyUsed:
    """Test popitem returns least frequently used item."""

    def test_popitem_returns_least_used_of_two(self):
        """When two items have different counts, least used should be evicted."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']  # Increment 'a'
        # 'b' has count 1, 'a' has count 2
        key, value = cache.popitem()
        assert key == 'b'
        assert value == 2

    def test_popitem_with_same_frequency(self):
        """When items have same frequency, one should be returned."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        # Both have count 1
        key, value = cache.popitem()
        assert key in ('a', 'b')
        assert value in (1, 2)

    def test_popitem_single_item(self):
        """Single item cache should return that item."""
        cache = LFUCache(maxsize=1)
        cache['x'] = 99
        key, value = cache.popitem()
        assert key == 'x'
        assert value == 99

    def test_popitem_empty_cache_raises_keyerror(self):
        """Empty cache popitem should raise KeyError."""
        cache = LFUCache(maxsize=5)
        with pytest.raises(KeyError):
            cache.popitem()


class TestEvictionWithMaxSize:
    """Test eviction behavior when cache is full."""

    def test_eviction_prefers_higher_frequency(self):
        """When full, item with higher frequency should stay."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Evicts 'a' (count 1)
        cache['a']  # Now 'a' has count 2
        cache['d'] = 4  # Should evict 'b' (count 1), keep 'a' (count 2)
        assert 'a' in cache
        assert 'b' not in cache

    def test_eviction_order_with_three_items(self):
        """Test eviction order with three items of varying frequencies."""
        cache = LFUCache(maxsize=2)
        cache['x'] = 1
        cache['y'] = 2
        cache['z'] = 3  # Evicts 'x' (count 1)
        cache['x']  # 'x' back with count 2
        cache['w'] = 4  # Evicts 'y' (count 1)
        assert 'x' in cache
        assert 'w' in cache
        assert 'y' not in cache
        assert 'z' not in cache


class TestLFUReferenceModel:
    """Differential tests comparing LFUCache against a reference model."""

    def test_random_sequence_agrees_with_reference_model(self):
        """Random sequence of operations should match reference model."""
        import random
        random.seed(42)

        for i in range(20):
            maxsize = random.randint(1, 5)
            cache = LFUCache(maxsize=maxsize)
            
            # Reference model
            ref_counter = {}
            ref_data = {}
            
            # Random operations
            for j in range(10):
                op = random.choice(['set', 'get', 'delete'])
                if op == 'set':
                    key = chr(ord('a') + random.randint(0, 5))
                    value = random.randint(1, 100)
                    cache[key] = value
                    ref_counter[key] = 1
                    ref_data[key] = value
                elif op == 'get' and key in ref_data:
                    cache[key]
                    ref_counter[key] = ref_counter.get(key, 0) + 1
                elif op == 'delete' and key in ref_data:
                    del cache[key]
                    del ref_counter[key]
                    del ref_data[key]
                
                # Check sizes agree
                assert len(cache) == len(ref_data)
                
                # Check all keys present
                for k in list(cache.keys()):
                    assert k in ref_data
                    assert cache[k] == ref_data[k]
                
                # Check counters agree
                for k in ref_counter:
                    assert cache._LFUCache__counter[k] == ref_counter[k]

    def test_deterministic_sequence_agrees(self):
        """Deterministic sequence should match reference model."""
        cache = LFUCache(maxsize=3)
        
        # Reference model
        ref_counter = {}
        ref_data = {}
        
        # Sequence: set a, set b, get a, set c, get a, get b
        ops = [
            ('a', 'set', 1),
            ('b', 'set', 2),
            ('a', 'get', None),
            ('c', 'set', 3),
            ('a', 'get', None),
            ('b', 'get', None),
        ]
        
        for key, op, value in ops:
            if op == 'set':
                cache[key] = value
                ref_counter[key] = 1
                ref_data[key] = value
            elif op == 'get':
                cache[key]
                ref_counter[key] = ref_counter.get(key, 0) + 1
        
        assert len(cache) == len(ref_data)
        for k in cache:
            assert k in ref_data
            assert cache[k] == ref_data[k]
        for k in ref_counter:
            assert cache._LFUCache__counter[k] == ref_counter[k]


class TestBoundaryConditions:
    """Tests for boundary conditions."""

    def test_maxsize_one(self):
        """Cache with maxsize=1 should evict immediately."""
        cache = LFUCache(maxsize=1)
        cache['a'] = 1
        assert len(cache) == 1
        cache['b'] = 2
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_maxsize_zero_initially(self):
        """Cache with maxsize=0 should not accept any items."""
        cache = LFUCache(maxsize=0)
        assert len(cache) == 0
        with pytest.raises(ValueError):
            cache['a'] = 1

    def test_many_items_then_check_counts(self):
        """Many items should maintain correct counts."""
        cache = LFUCache(maxsize=100)
        for i in range(50):
            cache[f'key{i}'] = i
        # All should have count 1
        for i in range(50):
            assert cache._LFUCache__counter[f'key{i}'] == 1


class TestCrossMethodConsistency:
    """Tests checking consistency across different methods."""

    def test_contains_agrees_with_getitem_at_boundary(self):
        """k in cache should agree with cache[k] succeeding."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert ('a' in cache) == True
        try:
            cache['a']
            reachable = True
        except KeyError:
            reachable = False
        assert ('a' in cache) == reachable

    def test_get_agrees_with_contains(self):
        """cache.get(k) should agree with k in cache."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        sentinel = object()
        assert (cache.get('a', sentinel) is not sentinel) == ('a' in cache)
        assert (cache.get('b', sentinel) is sentinel) == ('b' not in cache)

    def test_del_succeeds_when_contains_true(self):
        """del cache[k] should succeed iff k in cache."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        try:
            del cache['a']
            succeeded = True
        except KeyError:
            succeeded = False
        assert ('a' in cache) == succeeded

    def test_len_agrees_with_list_length(self):
        """len(cache) should equal len(list(cache))."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']
        assert len(cache) == len(list(cache))


class TestEquivalentCallForms:
    """Test that omitting arguments behaves like passing defaults."""

    def test_setitem_without_cache_setitem_arg(self):
        """Default cache_setitem should work."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        assert cache['a'] == 1

    def test_getitem_without_cache_getitem_arg(self):
        """Default cache_getitem should work."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        val = cache['a']
        assert val == 1

    def test_delitem_without_cache_delitem_arg(self):
        """Default cache_delitem should work."""
        cache = LFUCache(maxsize=5)
        cache['a'] = 1
        del cache['a']
        assert 'a' not in cache
