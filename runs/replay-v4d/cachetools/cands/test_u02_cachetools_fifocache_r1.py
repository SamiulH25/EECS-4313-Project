from cachetools import *  # noqa: F401,F403
"""Pytest tests for FIFOCache covering risk points and documented behavior."""

import pytest
from hypothesis import given, settings, strategies as st
import collections


class TestFIFOCacheInit:
    """Tests for FIFOCache.__init__."""

    def test_init_with_maxsize_zero(self):
        """Cache with maxsize=0 should reject items immediately."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=0)
        assert len(cache) == 0
        with pytest.raises(KeyError):
            cache[1] = 1

    def test_init_with_default_getsizeof(self):
        """Cache should initialize without getsizeof parameter."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        assert cache.maxsize == 5
        assert cache.currsize == 0

    def test_init_with_custom_getsizeof(self):
        """Cache should accept custom getsizeof function."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5, getsizeof=lambda x: 10)
        assert cache.maxsize == 5
        assert cache.getsizeof(1) == 10


class TestFIFOCacheSetItem:
    """Tests for FIFOCache.__setitem__."""

    def test_setitem_updates_order_on_existing_key(self):
        """Setting an existing key should move it to the end (most recently used)."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['a'] = 10  # Update 'a', should move to end
        cache['c'] = 3
        # Pop order should be b, c, a (not a, b, c)
        assert list(cache.keys()) == ['b', 'c', 'a']

    def test_setitem_respects_maxsize_fifo(self):
        """When full, setitem should evict oldest item first."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Should evict 'a'
        assert len(cache) == 2
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache

    def test_setitem_preserves_fifo_order(self):
        """Multiple setitems should maintain FIFO insertion order."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=10)
        for i in range(5):
            cache[i] = i * 2
        assert list(cache.keys()) == [0, 1, 2, 3, 4]

    def test_setitem_with_empty_cache(self):
        """Setting item on empty cache should work normally."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        cache['x'] = 100
        assert len(cache) == 1
        assert cache['x'] == 100


class TestFIFOCacheDelItem:
    """Tests for FIFOCache.__delitem__."""

    def test_delitem_removes_from_order(self):
        """Deleting an item should remove it from the order tracking."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        del cache['a']
        assert 'a' not in cache
        assert list(cache.keys()) == ['b']

    def test_delitem_does_not_affect_fifo_order_of_remaining(self):
        """Deleting middle item should not shift remaining items."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']
        # Order should be a, c (not c, a)
        assert list(cache.keys()) == ['a', 'c']

    def test_delitem_from_single_item_cache(self):
        """Deleting the last item should leave empty cache."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=1)
        cache['x'] = 1
        del cache['x']
        assert len(cache) == 0
        assert 'x' not in cache


class TestFIFOCachePopItem:
    """Tests for FIFOCache.popitem."""

    def test_popitem_returns_first_inserted(self):
        """popitem should return the oldest inserted item."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1
        assert len(cache) == 2
        assert 'a' not in cache

    def test_popitem_empty_cache_raises_keyerror(self):
        """popitem on empty cache should raise KeyError."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        with pytest.raises(KeyError) as exc_info:
            cache.popitem()
        assert "FIFOCache is empty" in str(exc_info.value)

    def test_popitem_removes_from_cache(self):
        """popitem should remove the item from the cache."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        cache['x'] = 100
        key, value = cache.popitem()
        assert key == 'x'
        assert value == 100
        assert len(cache) == 0
        assert 'x' not in cache

    def test_popitem_multiple_items(self):
        """Multiple popitems should return items in FIFO order."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=10)
        for i in range(5):
            cache[f'key{i}'] = i
        results = []
        while len(cache) > 0:
            key, value = cache.popitem()
            results.append((key, value))
        # Results should be in insertion order: key0, key1, key2, key3, key4
        expected_keys = [f'key{i}' for i in range(5)]
        assert [r[0] for r in results] == expected_keys


class TestFIFOCacheCrossMethodConsistency:
    """Tests for consistency between methods at boundaries."""

    def test_len_and_contains_agree(self):
        """len() and __contains__ should agree."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        cache['a'] = 1
        assert len(cache) == 1
        assert 'a' in cache
        del cache['a']
        assert len(cache) == 0
        assert 'a' not in cache

    def test_get_and_missing_agree(self):
        """get() and __missing__ should behave consistently."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        cache['x'] = 100
        assert cache.get('x') == 100
        assert cache.get('y') is None
        try:
            cache['z']  # This triggers __missing__ if defined
        except KeyError:
            pass  # Expected for missing key

    def test_iter_and_len_agree(self):
        """Iterating should yield same count as len()."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=10)
        for i in range(7):
            cache[i] = i * 2
        count = sum(1 for _ in cache)
        assert count == len(cache)


class TestFIFOCacheFullnessBoundary:
    """Tests at the boundary of cache capacity."""

    def test_exact_maxsize_fill(self):
        """Cache should hold exactly maxsize items."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=3)
        for i in range(3):
            cache[i] = i
        assert len(cache) == 3

    def test_one_over_maxsize_evicts_oldest(self):
        """Adding one over maxsize should evict oldest."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=3)
        for i in range(4):
            cache[i] = i
        # Should have evicted 0, keeping 1, 2, 3
        assert len(cache) == 3
        assert 0 not in cache
        assert 1 in cache
        assert 2 in cache
        assert 3 in cache

    def test_currsize_tracks_correctly(self):
        """currsize should match actual number of items."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=5)
        assert cache.currsize == 0
        cache['a'] = 1
        assert cache.currsize == 1
        cache['b'] = 2
        assert cache.currsize == 2
        del cache['a']
        assert cache.currsize == 1


class TestFIFOCacheHypothesis:
    """Hypothesis-based differential tests."""

    @given(st.integers(min_value=1, max_value=10), st.lists(st.integers(), min_size=1, max_size=20))
    @settings(max_examples=50)
    def test_fifo_vs_ordered_dict(self, maxsize, insertions):
        """FIFOCache behavior should match OrderedDict FIFO semantics."""
        from cachetools import FIFOCache
        cache = FIFOCache(maxsize=maxsize)
        
        # Reference model using OrderedDict
        ref = collections.OrderedDict()
        
        for val in insertions:
            cache[val] = val
            ref[val] = val
            
            # Check length matches
            assert len(cache) == len(ref), f"Length mismatch after {val}"
            
            # Check contains matches
            for k in ref:
                assert (k in cache) == (k in ref), f"Contains mismatch for {k}"
            
            # Check keys are in same order
            cache_keys = list(cache.keys())
            ref_keys = list(ref.keys())
            assert cache_keys == ref_keys, f"Key order mismatch: {cache_keys} vs {ref_keys}"
            
            # Check values match
            for k in cache:
                assert cache[k] == ref[k], f"Value mismatch for {k}: {cache[k]} vs {ref[k]}"
    
    @given(st.integers(min_value=1, max_value=10), st.lists(st.integers(), min_size=1, max_size=20))
    @settings(max_examples=50)
    def test_popitem_fifo_order(self, maxsize, insertions):
        """popitem should always return items in FIFO order."""
        from cachetools import FIFOCache
        
        # First build up the cache
        cache = FIFOCache(maxsize=maxsize)
        for val in insertions:
            cache[val] = val
        
        # Now pop all items and verify they come out in FIFO order
        popped = []
        while len(cache) > 0:
            key, value = cache.popitem()
            popped.append(key)
        
        # The popped order should be the original insertion order of items that remain
        # We need to track which items were actually inserted and their order
        ref_order = []
        temp_ref = collections.OrderedDict()
        for val in insertions:
            temp_ref[val] = val
            # Simulate eviction
            while len(temp_ref) > maxsize:
                old_key = next(iter(temp_ref))
                del temp_ref[old_key]
                ref_order.append(old_key)
        
        # Items still in cache should be in insertion order
        final_items = [k for k in temp_ref.keys()]
        assert popped == final_items, f"Expected {final_items}, got {popped}"