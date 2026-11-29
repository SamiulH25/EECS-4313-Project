from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import MRUCache
from collections import OrderedDict


class ReferenceMRUCache:
    """Reference implementation of MRU cache for comparison."""
    def __init__(self, maxsize):
        self._maxsize = maxsize
        self._data = {}
        self._order = []  # list of keys in access order (oldest first)

    def __getitem__(self, key):
        value = self._data[key]
        if key in self._order:
            self._order.remove(key)
        self._order.append(key)
        return value

    def __setitem__(self, key, value):
        if key in self._data:
            if key in self._order:
                self._order.remove(key)
            self._order.append(key)
        else:
            if len(self._data) >= self._maxsize and len(self._data) > 0:
                oldest_key = self._order.pop(0)
                del self._data[oldest_key]
            self._data[key] = value
            self._order.append(key)

    def __delitem__(self, key):
        del self._data[key]
        self._order.remove(key)

    def popitem(self):
        if not self._data:
            raise KeyError("MRUCache is empty")
        most_recent = self._order[-1]
        key = self._order.pop()
        del self._data[key]
        return key, self._data.get(key)

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data


def create_mru(maxsize):
    with pytest.warns(DeprecationWarning):
        return MRUCache(maxsize)


class TestMRUCacheUpdateOrder:
    """Test that __update correctly moves accessed items to the front (most recent)."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_update_moves_to_most_recent(self, maxsize):
        """Accessing an item should move it to the most recently used position."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        # 'a' was inserted before 'b', so 'b' is more recent
        assert list(cache) == ['a', 'b']
        
        # Access 'a' - it should become most recent
        _ = cache['a']
        assert list(cache) == ['b', 'a'], "Accessed key should be moved to end"
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_update_does_not_duplicate(self, maxsize):
        """Accessing an existing item should not add a duplicate entry."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        initial_len = len(cache)
        _ = cache['a']
        assert len(cache) == initial_len, "Should not increase size on access"


class TestMRUCacheGetItemMissingCheck:
    """Test the risk point at L252: checking if key exists before updating order."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_getitem_missing_key_raises(self, maxsize):
        """Getting a missing key should raise KeyError, not silently succeed."""
        cache = create_mru(maxsize)
        with pytest.raises(KeyError):
            _ = cache['nonexistent']
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_getitem_existing_key_updates_order(self, maxsize):
        """Getting an existing key should update its position in MRU order."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        initial_order = list(cache)
        _ = cache['a']
        # 'a' should now be after 'b' since we just accessed it
        assert list(cache) == ['b', 'a']
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_getitem_does_not_add_missing(self, maxsize):
        """Getting a non-existent key should not add it to the cache."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        initial_len = len(cache)
        try:
            _ = cache['b']
        except KeyError:
            pass
        assert len(cache) == initial_len, "Missing key should not be added"


class TestMRUCachePopitemReturnsMostRecent:
    """Test that popitem returns the MOST RECENTLY USED item."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_popitem_returns_last_accessed(self, maxsize):
        """popitem should return the most recently accessed/inserted item."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'c', "Should return most recently inserted"
        assert value == 3
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_popitem_respects_access_order(self, maxsize):
        """popitem should return the most recently accessed item even if inserted earlier."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        # Access 'a' to make it most recent
        _ = cache['a']
        key, value = cache.popitem()
        assert key == 'a', "Should return most recently accessed"
        assert value == 1
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_popitem_empty_cache_raises(self, maxsize):
        """popitem on empty cache should raise KeyError."""
        cache = create_mru(maxsize)
        with pytest.raises(KeyError, match="empty"):
            cache.popitem()


class TestMRUCacheSetitemUpdatesOrder:
    """Test that setitem updates the MRU order correctly."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_setitem_updates_order_of_existing_key(self, maxsize):
        """Setting a new value for an existing key should move it to MRU position."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['a'] = 10  # Update 'a'
        assert list(cache) == ['b', 'a'], "Updated key should be at end"
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_setitem_at_full_cache_evicts_oldest(self, maxsize):
        """When cache is full, setitem should evict the least recently used."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['d'] = 4  # Should evict 'a' (least recent)
        assert 'a' not in cache
        assert 'd' in cache
        assert len(cache) == maxsize
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_setitem_new_key_at_full_cache(self, maxsize):
        """Adding a new key to a full cache should evict appropriately."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['d'] = 4  # Evicts 'a'
        cache['e'] = 5  # Evicts 'b'
        assert 'b' not in cache
        assert len(cache) == maxsize


class TestMRUCacheDelitemRemovesFromOrder:
    """Test that delitem correctly removes from both data and order."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_delitem_removes_from_order(self, maxsize):
        """Deleting a key should remove it from the order tracking."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        del cache['a']
        assert 'a' not in cache
        assert len(cache) == maxsize - 1
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_delitem_on_single_item(self, maxsize):
        """Deleting the only item should leave empty cache."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        del cache['a']
        assert len(cache) == 0
        assert 'a' not in cache


class TestMRUCacheBoundaryMaxsizeZero:
    """Test boundary condition where maxsize is zero."""

    def test_maxsize_zero_no_items_allowed(self):
        """Cache with maxsize=0 should not accept any items."""
        cache = create_mru(0)
        with pytest.raises(KeyError):
            cache['a'] = 1
        assert len(cache) == 0
    
    def test_maxsize_zero_popitem_raises(self):
        """popitem on zero-size cache should raise immediately."""
        cache = create_mru(0)
        with pytest.raises(KeyError):
            cache.popitem()


class TestMRUCacheDifferentialRandomOperations:
    """Hypothesis-based differential tests comparing MRUCache against reference."""

    @given(st.integers(min_value=1, max_value=10),
          st.lists(st.integers(), min_size=0, max_size=20))
    def test_random_operations_consistency_insertion(self, maxsize, values):
        """Random insertion operations should produce consistent results."""
        mru = create_mru(maxsize)
        ref = ReferenceMRUCache(maxsize)
        
        for i, val in enumerate(values):
            mru[i] = val
            ref[i] = val
        
        # Check all keys present
        for i in range(len(values)):
            assert i in mru, f"Key {i} missing from MRUCache"
            assert i in ref, f"Key {i} missing from Reference"
            assert mru[i] == ref[i], f"Value mismatch for key {i}"
        
        # Check order consistency
        mru_keys = list(mru)
        ref_keys = list(ref)
        assert mru_keys == ref_keys, f"Order mismatch: {mru_keys} vs {ref_keys}"

    @given(st.integers(min_value=1, max_value=10),
          st.lists(st.integers(), min_size=0, max_size=20))
    def test_random_operations_consistency_with_access(self, maxsize, values):
        """Random operations with intermediate accesses should be consistent."""
        import random
        mru = create_mru(maxsize)
        ref = ReferenceMRUCache(maxsize)
        
        for i, val in enumerate(values):
            mru[i] = val
            ref[i] = val
            
            # Randomly access some existing keys
            if i > 0:
                indices = list(range(i))
                if random.random():
                    idx = random.randint(0, min(i-1, len(indices)-1))
                    _ = mru[indices[idx]]
                    _ = ref[indices[idx]]
        
        for i in range(len(values)):
            assert i in mru
            assert i in ref
            assert mru[i] == ref[i]

    @given(st.integers(min_value=1, max_value=10),
          st.lists(st.integers(), min_size=0, max_size=20))
    def test_random_popitem_consistency(self, maxsize, values):
        """Random popitem operations should be consistent."""
        mru = create_mru(maxsize)
        ref = ReferenceMRUCache(maxsize)
        
        for i, val in enumerate(values):
            mru[i] = val
            ref[i] = val
        
        while len(mru) > 0:
            k1, v1 = mru.popitem()
            k2, v2 = ref.popitem()
            assert k1 == k2, f"Popitem key mismatch: {k1} vs {k2}"
            assert v1 == v2, f"Popitem value mismatch: {v1} vs {v2}"


class TestMRUCacheCrossMethodConsistency:
    """Tests cross-method consistency at boundaries."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_contains_agrees_with_getitem(self, maxsize):
        """k in c should agree with c[k] succeeding."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        
        for key in ['a', 'b', 'c']:
            in_cache = key in cache
            try:
                _ = cache[key]
                reachable = True
            except KeyError:
                reachable = False
            assert in_cache == reachable, f"Contains({key})={in_cache} != getitem({key}) reachable={reachable}"

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_iter_agrees_with_contains(self, maxsize):
        """Iterating over cache should yield same keys as contains check."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        for key in cache:
            assert key in cache, f"Key {key} in iteration but not in cache"
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_len_agrees_with_iter_count(self, maxsize):
        """len(c) should equal count of keys in iteration."""
        cache = create_mru(maxsize)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        assert len(cache) == sum(1 for _ in cache)


class TestMRUCacheEquivalentCallForms:
    """Test that equivalent call forms produce identical behavior."""

    def test_default_and_explicit_getsizeof(self):
        """Default getsizeof should behave like explicit None."""
        with pytest.warns(DeprecationWarning):
            cache1 = MRUCache(maxsize=2)
        with pytest.warns(DeprecationWarning):
            cache2 = MRUCache(maxsize=2, getsizeof=None)
        
        cache1['a'] = 1
        cache2['a'] = 1
        cache1['b'] = 2
        cache2['b'] = 2
        
        assert list(cache1) == list(cache2)
        assert cache1['a'] == cache2['a']
        assert cache1['b'] == cache2['b']

    def test_default_and_explicit_maxsize(self):
        """Default maxsize behavior should work correctly."""
        with pytest.warns(DeprecationWarning):
            cache = MRUCache(maxsize=2)
        
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3  # Should evict 'a'
        
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache
        assert len(cache) == 2


class TestMRUCacheEvictionPatterns:
    """Test various eviction patterns."""

    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_eviction_writes_only_pattern(self, maxsize):
        """Items inserted without access should be evicted in FIFO order."""
        cache = create_mru(maxsize)
        for i in range(maxsize + 2):
            cache[i] = i
        
        # All but last two should be evicted
        for i in range(maxsize):
            assert i not in cache, f"Key {i} should have been evicted"
        assert maxsize in cache
        assert maxsize + 1 in cache
    
    @pytest.mark.parametrize("maxsize", [1, 2, 3])
    def test_eviction_with_access_pattern(self, maxsize):
        """Items that are accessed should survive longer than unaccessed ones."""
        cache = create_mru(maxsize)
        for i in range(maxsize + 2):
            cache[i] = i
            if i < maxsize:
                _ = cache[i]  # Access early items
        
        # Last inserted items should remain
        assert maxsize in cache
        assert maxsize + 1 in cache
        # Early items might or might not be evicted depending on access pattern