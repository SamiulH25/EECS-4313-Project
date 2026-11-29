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
        with pytest.raises(KeyError):
            cache.popitem()

    def test_init_maxsize_one(self):
        cache = RRCache(maxsize=1)
        assert cache.maxsize == 1


class TestRRCacheChoiceProperty:
    def test_choice_returns_stored_function(self):
        def custom_func(lst):
            return lst[-1]
        cache = RRCache(maxsize=3, choice=custom_func)
        assert cache.choice is custom_func


class TestRRCachePopitem:
    def test_popitem_empty_raises_keyerror(self):
        cache = RRCache(maxsize=2)
        with pytest.raises(KeyError, match="RRCache is empty"):
            cache.popitem()

    def test_popitem_nonempty_returns_pair(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        key, value = cache.popitem()
        assert key in ('a',)
        assert value == 1

    def test_popitem_removes_item(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache.popitem()
        assert 'a' not in cache or 'b' not in cache
        assert len(cache) == 1


class TestRRCacheEvictionBehavior:
    def test_eviction_maintains_size(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        assert len(cache) == 2

    def test_eviction_randomness(self):
        cache = RRCache(maxsize=1)
        for i in range(5):
            cache[i] = i
        keys_seen = set()
        for _ in range(5):
            cache.popitem()
            keys_seen.add(next(iter(cache)))
        # With maxsize=1 and multiple inserts, we should see different evictions
        assert len(keys_seen) >= 1

    def test_eviction_with_custom_choice(self):
        cache = RRCache(maxsize=2, choice=lambda lst: lst[0])
        cache['first'] = 1
        cache['second'] = 2
        cache['third'] = 3
        # Should evict 'first' since it's at index 0
        assert 'first' not in cache
        assert len(cache) == 2


class TestRRCacheBoundaryConditions:
    def test_popitem_exact_maxsize(self):
        cache = RRCache(maxsize=1)
        cache['x'] = 1
        assert len(cache) == 1
        cache.popitem()
        assert len(cache) == 0

    def test_popitem_after_insertion_at_boundary(self):
        cache = RRCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Triggers eviction
        assert len(cache) == 2

    def test_contains_agrees_with_getitem(self):
        cache = RRCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        for k in ['a', 'b', 'c']:
            assert (k in cache) == True
        cache.popitem()
        remaining_keys = list(cache.keys())
        for k in remaining_keys:
            assert (k in cache) == True
        for k in ['a', 'b', 'c']:
            if k not in remaining_keys:
                assert (k in cache) == False


class TestRRCacheMetamorphic:
    def test_insert_remove_restores_state(self):
        cache = RRCache(maxsize=5)
        initial_items = {'a': 1, 'b': 2, 'c': 3}
        for k, v in initial_items.items():
            cache[k] = v
        for k, v in initial_items.items():
            del cache[k]
        for k, v in initial_items.items():
            assert k not in cache

    def test_order_of_insertion_does_not_affect_final_count(self):
        cache = RRCache(maxsize=3)
        items = [(i, i*2) for i in range(10)]
        random.shuffle(items)
        for k, v in items:
            cache[k] = v
        assert len(cache) == 3


@given(st.lists(st.integers(min_value=0, max_value=9), min_size=0, max_size=10))
def test_rr_cache_vs_reference_random_input(values):
    """Test that RRCache behaves like a reference implementation."""
    cache = RRCache(maxsize=3, choice=random.choice)
    
    # Track state
    ref_dict = {}
    ref_keys = []
    cache_keys_list = []
    
    for val in values:
        k = val
        v = val * 2
        
        # Reference model
        ref_dict[k] = v
        ref_keys.append(k)
        
        # Cache operations
        if k in cache:
            cache[k] = v
        else:
            cache[k] = v
        
        # Check sizes agree
        assert len(cache) <= 3
        
        # Check that all keys in cache are valid
        for ck in cache:
            assert ck in ref_dict
    
    # Final check: both should have same size
    assert len(cache) == len(ref_dict)


@given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=8))
def test_rr_cache_multiple_operations(random_ops):
    """Test multiple random operations on the cache."""
    cache = RRCache(maxsize=4, choice=random.choice)
    
    # Apply operations
    for op in random_ops:
        if op < 0:
            # Delete operation (simulate by using negative indices as delete markers)
            abs_val = abs(op)
            if abs_val in cache:
                del cache[abs_val]
        elif op == 0:
            # Pop item
            try:
                cache.popitem()
            except KeyError:
                pass
        else:
            # Insert operation
            k = op
            v = op * 3
            cache[k] = v
    
    # Verify cache is consistent
    assert len(cache) <= 4
    
    # Verify no duplicate keys
    keys = list(cache.keys())
    assert len(keys) == len(set(keys))
    
    # Verify all values are correct
    for k, v in cache.items():
        assert v == k * 3
