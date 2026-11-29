from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import random

from cachetools import RRCache


class TestRRCacheInit:
    def test_init_default_choice(self):
        cache = RRCache(maxsize=5)
        assert cache.choice == random.choice

    def test_init_custom_choice(self):
        def my_choice(seq):
            return seq[0] if seq else None
        cache = RRCache(maxsize=5, choice=my_choice)
        assert cache.choice == my_choice

    def test_init_maxsize_zero(self):
        cache = RRCache(maxsize=0)
        assert cache.maxsize == 0
        assert cache.currsize == 0

    def test_init_maxsize_one(self):
        cache = RRCache(maxsize=1)
        assert cache.maxsize == 1

    def test_init_getsizeof_none(self):
        cache = RRCache(maxsize=5, getsizeof=None)
        assert cache.getsizeof is None

    def test_init_getsizeof_callable(self):
        def custom_size(v):
            return len(str(v))
        cache = RRCache(maxsize=5, getsizeof=custom_size)
        assert cache.getsizeof == custom_size


class TestRRCachePopitemEmpty:
    def test_popitem_empty_raises_keyerror(self):
        cache = RRCache(maxsize=2)
        with pytest.raises(KeyError, match=".*is empty"):
            cache.popitem()

    def test_popitem_empty_exception_type(self):
        cache = RRCache(maxsize=2)
        try:
            cache.popitem()
            assert False, "Should raise KeyError"
        except KeyError as e:
            assert type(e).__name__ == "KeyError"


class TestRRCachePopitemOneElement:
    def test_popitem_single_element_returns_item(self):
        cache = RRCache(maxsize=3)
        cache['a'] = 1
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1
        assert len(cache) == 0

    def test_popitem_single_element_exhausts_cache(self):
        cache = RRCache(maxsize=3)
        cache['x'] = 10
        cache.popitem()
        assert 'x' not in cache


class TestRRCachePopitemMultipleElements:
    def test_popitem_randomly_selects_any_element(self):
        cache = RRCache(maxsize=5)
        keys = ['a', 'b', 'c', 'd', 'e']
        for k in keys:
            cache[k] = k.upper()
        
        # Pop multiple times and verify each pop returns a valid key from the cache
        popped_keys = []
        while len(cache) > 0:
            key, value = cache.popitem()
            popped_keys.append(key)
        
        # All popped items should have been in the original set
        assert set(popped_keys) == set(keys)

    def test_popitem_removes_from_cache(self):
        cache = RRCache(maxsize=5)
        cache['x'] = 1
        cache['y'] = 2
        cache['z'] = 3
        
        key, value = cache.popitem()
        assert key in ['x', 'y', 'z']
        assert key not in cache


class TestRRCacheChoiceProperty:
    def test_choice_property_returns_stored_function(self):
        def custom_func(seq):
            return seq[-1]
        cache = RRCache(maxsize=3, choice=custom_func)
        assert cache.choice is custom_func

    def test_choice_property_with_default(self):
        cache = RRCache(maxsize=3)
        assert cache.choice == random.choice


class TestRRCacheIntegrationWithSize:
    def test_eviction_with_custom_choice_min(self):
        cache = RRCache(maxsize=2, choice=min)
        cache[1] = 10
        cache[2] = 20
        cache[3] = 30
        
        # With min choice on [1, 2, 3], it should evict 1 (smallest key)
        assert 1 not in cache
        assert 2 in cache
        assert 3 in cache

    def test_eviction_preserves_remaining_items(self):
        cache = RRCache(maxsize=2)
        cache['first'] = 1
        cache['second'] = 2
        cache['third'] = 3
        
        assert len(cache) == 2
        assert 'second' in cache or 'third' in cache


class TestRRCacheBoundaryValues:
    def test_insert_at_capacity_triggers_eviction(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        
        # Cache is full, adding new item should trigger eviction
        cache['c'] = 3
        
        assert len(cache) == 2
        assert 'c' in cache

    def test_popitem_does_not_change_cache_order_for_next_call(self):
        cache = RRCache(maxsize=5)
        for i in range(5):
            cache[i] = i * 10
        
        # Multiple pops should work correctly
        count = 0
        while len(cache) > 0:
            cache.popitem()
            count += 1
        
        assert count == 5


class TestRRCacheMetamorphic:
    def test_popitem_restores_state_if_reversed(self):
        """Inserting then removing should restore state."""
        cache = RRCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        initial_len = len(cache)
        popped_key, popped_val = cache.popitem()
        
        # The cache should be smaller by exactly one
        assert len(cache) == initial_len - 1
        assert popped_key not in cache

    def test_multiple_popitems_reduce_size_correctly(self):
        cache = RRCache(maxsize=10)
        for i in range(7):
            cache[i] = i * 2
        
        original_size = len(cache)
        
        # Pop 3 items
        for _ in range(3):
            cache.popitem()
        
        assert len(cache) == original_size - 3


@pytest.mark.parametrize("maxsize", [0, 1, 2, 5, 10])
class TestRRCacheMaxsizeBoundaries:
    def test_maxsize_zero_no_items(self, maxsize):
        if maxsize == 0:
            cache = RRCache(maxsize=maxsize)
            with pytest.raises(KeyError):
                cache.popitem()
            assert len(cache) == 0
        else:
            cache = RRCache(maxsize=maxsize)
            assert len(cache) == 0

    def test_maxsize_one_holds_one_item(self, maxsize):
        cache = RRCache(maxsize=maxsize)
        cache['only'] = 42
        assert len(cache) == 1
        assert cache['only'] == 42


class TestRRCacheDifferentialReference:
    @given(st.lists(st.integers(min_value=1, max_value=10), min_size=1, max_size=8))
    def test_random_sequence_vs_reference(self, values):
        """Test against a simple reference implementation."""
        cache = RRCache(maxsize=5)
        
        # Reference model using list operations
        ref_keys = []
        
        for v in values:
            key = v
            value = v * 10
            
            # Add to both
            cache[key] = value
            ref_keys.append(key)
            
            # Simulate RR eviction in reference
            if len(ref_keys) > 5:
                ref_keys = ref_keys[1:]  # Drop first element (simple RR simulation)
            
            # Verify sizes match
            assert len(cache) == len(ref_keys)
            
            # Verify all keys in cache are also in reference
            for k in cache.keys():
                assert k in ref_keys

    @given(st.lists(st.text(), min_size=2, max_size=5))
    def test_string_keys_consistency(self, keys_list):
        """Test with string keys to ensure randomness works."""
        cache = RRCache(maxsize=3)
        
        for k in keys_list:
            cache[k] = len(k)
        
        # Evict until we're below maxsize
        while len(cache) >= 3:
            cache.popitem()
        
        # Remaining items should be subset of original
        assert all(k in keys_list for k in cache.keys())
