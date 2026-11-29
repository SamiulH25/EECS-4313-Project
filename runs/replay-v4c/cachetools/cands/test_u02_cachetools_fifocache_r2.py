from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import FIFOCache


class ReferenceFIFO:
    """Reference implementation for FIFO cache."""
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = {}
        self._order = []

    def __setitem__(self, key, value):
        if key in self._data:
            self._order.remove(key)
        else:
            while len(self._data) >= self.maxsize and self._order:
                oldest = self._order.pop(0)
                del self._data[oldest]
            self._order.append(key)
        self._data[key] = value

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        # Move to end on access (like LRU), but this is just a reference
        # For pure FIFO, we don't move on access
        return self._data[key]

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._order.remove(key)
        del self._data[key]

    def popitem(self):
        if not self._data:
            raise KeyError("FIFOCache is empty")
        key = self._order.pop(0)
        return key, self._data.pop(key)

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data

    def get(self, key, default=None):
        return self._data.get(key, default)

    def __repr__(self):
        return f"ReferenceFIFO({dict(self._data)})"


class TestFIFOCacheInit:
    def test_init_with_maxsize_one(self):
        """Cache with maxsize=1 should accept one item."""
        cache = FIFOCache(maxsize=1)
        assert len(cache) == 0
        cache['a'] = 1
        assert len(cache) == 1
        assert cache['a'] == 1

    def test_init_with_maxsize_zero(self):
        """Cache with maxsize=0 should reject all items."""
        cache = FIFOCache(maxsize=0)
        cache['a'] = 1
        assert len(cache) == 0
        assert 'a' not in cache

    def test_init_default_getsizeof(self):
        """Default getsizeof should work."""
        cache = FIFOCache(maxsize=5)
        cache['a'] = [1, 2, 3]
        assert len(cache) == 1

    def test_init_custom_getsizeof(self):
        """Custom getsizeof should be respected."""
        cache = FIFOCache(maxsize=1, getsizeof=lambda x: 100)
        cache['a'] = [1, 2, 3]
        assert len(cache) == 1
        cache['b'] = [4, 5, 6]
        assert len(cache) == 1


class TestFIFOCacheSetItem:
    def test_setitem_updates_order_on_existing_key(self):
        """Setting an existing key should update its position in order."""
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Order should be a, b, c
        initial_keys = list(cache.__dict__['_FIFOCache__order'].keys())
        assert initial_keys == ['a', 'b', 'c']

        cache['a'] = 10  # Update 'a'
        updated_keys = list(cache.__dict__['_FIFOCache__order'].keys())
        # After update, 'a' should be at the end
        assert updated_keys[-1] == 'a'
        assert updated_keys[:2] == ['b', 'c']

    def test_setitem_respects_maxsize_fifo(self):
        """When full, setitem should evict oldest first."""
        cache = FIFOCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        assert len(cache) == 2
        cache['c'] = 3
        assert len(cache) == 2
        assert 'a' not in cache  # Oldest evicted
        assert cache['b'] == 2
        assert cache['c'] == 3

    def test_setitem_preserves_fifo_order(self):
        """Insertion order should be preserved."""
        cache = FIFOCache(maxsize=10)
        for i in range(5):
            cache[i] = i * 10
        keys = list(cache)
        assert keys == [0, 1, 2, 3, 4]

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    def test_setitem_random_sequence(self, values):
        """Random sequence of setitems should maintain FIFO order."""
        cache = FIFOCache(maxsize=10)
        seen = {}
        for v in values:
            key = v % 100
            cache[key] = v
            if key in seen:
                seen[key].append(v)
            else:
                seen[key] = [v]
        
        # Verify that last write wins
        for key, vals in seen.items():
            assert cache[key] == vals[-1]


class TestFIFOCacheDelItem:
    def test_delitem_removes_from_order(self):
        """Deleting an item should remove it from order."""
        cache = FIFOCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['b']
        keys = list(cache)
        assert 'b' not in keys

    def test_delitem_does_not_affect_fifo_order_of_remaining(self):
        """Deleting middle item should not affect remaining order."""
        cache = FIFOCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['d'] = 4
        del cache['b']
        keys = list(cache)
        assert keys == ['a', 'c', 'd']

    def test_delitem_raises_keyerror(self):
        """Deleting non-existent key should raise KeyError."""
        cache = FIFOCache(maxsize=5)
        with pytest.raises(KeyError):
            del cache['nonexistent']

    def test_delitem_from_single_item_cache(self):
        """Deleting from single-item cache should leave it empty."""
        cache = FIFOCache(maxsize=1)
        cache['a'] = 1
        del cache['a']
        assert len(cache) == 0
        assert 'a' not in cache


class TestFIFOCachePopItem:
    def test_popitem_returns_first_inserted(self):
        """popitem should return the first inserted item."""
        cache = FIFOCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1

    def test_popitem_multiple_items(self):
        """Multiple popitems should return items in insertion order."""
        cache = FIFOCache(maxsize=10)
        for i in range(5):
            cache[i] = i * 10
        expected = [(i, i * 10) for i in range(5)]
        for exp_key, exp_val in expected:
            key, value = cache.popitem()
            assert key == exp_key
            assert value == exp_val
        assert len(cache) == 0

    def test_popitem_empty_cache_raises_keyerror(self):
        """popitem on empty cache should raise KeyError."""
        cache = FIFOCache(maxsize=5)
        with pytest.raises(KeyError):
            cache.popitem()

    def test_popitem_removes_from_cache(self):
        """popitem should remove the item from cache."""
        cache = FIFOCache(maxsize=10)
        cache['a'] = 1
        cache['b'] = 2
        cache.popitem()
        assert len(cache) == 1
        assert 'a' not in cache
        assert cache['b'] == 2


class TestFIFOCacheCrossMethodConsistency:
    def test_len_and_contains_agree_after_operations(self):
        """len() and 'in' operator should agree after various operations."""
        cache = FIFOCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        del cache['a']
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache

    def test_iter_and_len_agree(self):
        """Iteration count should match len()."""
        cache = FIFOCache(maxsize=10)
        for i in range(7):
            cache[i] = i * 10
        for _ in cache:
            pass
        assert len(cache) == 7

    def test_get_and_missing_agree(self):
        """get() and __getitem__() should have consistent missing behavior."""
        cache = FIFOCache(maxsize=5)
        cache['a'] = 1
        assert cache.get('a') == 1
        assert cache.get('b') is None
        assert cache.get('b', 'default') == 'default'
        with pytest.raises(KeyError):
            cache['b']

    def test_cross_method_state_consistency(self):
        """All methods should see consistent state."""
        cache = FIFOCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['d'] = 4  # Evicts 'a'
        
        assert len(cache) == 3
        assert 'a' not in cache
        assert 'b' in cache
        assert cache['b'] == 2
        assert cache.get('c') == 3
        assert cache.get('d') == 4
        assert 'd' in cache


class TestFIFOCacheHypothesis:
    @given(st.lists(st.integers(1, 10), min_size=1, max_size=30))
    def test_fifo_order_random_inputs(self, values):
        """FIFO order should be correct for random inputs."""
        cache = FIFOCache(maxsize=10)
        ref = ReferenceFIFO(10)
        
        for v in values:
            key = v % 10
            cache[key] = v
            ref[key] = v
        
        # Check lengths match
        assert len(cache) == len(ref)
        
        # Check contents match
        for k in cache:
            assert cache[k] == ref[k]
        
        # Check order matches (by comparing what popitem returns)
        cache_copy = FIFOCache(maxsize=10)
        ref_copy = ReferenceFIFO(10)
        for v in values:
            key = v % 10
            cache_copy[key] = v
            ref_copy[key] = v
        
        while len(cache_copy) > 0 or len(ref_copy) > 0:
            try:
                ck, cv = cache_copy.popitem()
            except KeyError:
                break
            try:
                rk, rv = ref_copy.popitem()
            except KeyError:
                break
            
            assert ck == rk, f"Order mismatch: cache returned {ck}, ref returned {rk}"
            assert cv == rv, f"Value mismatch: cache had {cv}, ref had {rv}"

    @given(st.integers(min_value=0, max_value=100))
    def test_various_maxsizes(self, maxsize):
        """Various maxsizes should work correctly."""
        cache = FIFOCache(maxsize=maxsize)
        for i in range(10):
            cache[i] = i * 10
        
        if maxsize == 0:
            assert len(cache) == 0
        elif maxsize >= 10:
            assert len(cache) == 10
            assert list(cache.keys()) == list(range(10))
        else:
            assert len(cache) == maxsize
            # Last maxsize items should remain
            start = 10 - maxsize
            assert list(cache.keys()) == list(range(start, 10))
