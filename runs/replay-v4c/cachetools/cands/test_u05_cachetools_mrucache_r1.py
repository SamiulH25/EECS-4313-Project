from cachetools import MRUCache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings, strategies as st
import warnings
from collections import OrderedDict


def create_ordered_dict():
    """Reference model: an ordered dict that tracks access order for MRU behavior."""
    return OrderedDict()


class ReferenceMRUCache:
    """Reference implementation of MRUCache using plain Python dicts and OrderedDict."""
    
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self.data = {}
        self.order = OrderedDict()
    
    def __getitem__(self, key):
        value = self.data[key]
        if key in self.order:
            self.order.move_to_end(key, last=False)  # Move to beginning (most recent)
        else:
            self.order[key] = None
        return value
    
    def __setitem__(self, key, value):
        self.data[key] = value
        if key in self.order:
            self.order.move_to_end(key, last=False)
        else:
            self.order[key] = None
        self._evict_if_needed()
    
    def __delitem__(self, key):
        del self.data[key]
        del self.order[key]
    
    def pop(self, key, default=None):
        if key not in self.data:
            if default is not None:
                return default
            raise KeyError(key)
        value = self.data.pop(key)
        del self.order[key]
        return value
    
    def __contains__(self, key):
        return key in self.data
    
    def __iter__(self):
        return iter(self.data)
    
    def __len__(self):
        return len(self.data)
    
    def get(self, key, default=None):
        if key in self.data:
            return self.__getitem__(key)
        return default
    
    def keys(self):
        return self.data.keys()
    
    def values(self):
        return self.data.values()
    
    def items(self):
        return self.data.items()
    
    def popitem(self):
        """Remove and return the (key, value) pair most recently used."""
        try:
            key = next(iter(self.order))
        except StopIteration:
            raise KeyError("MRUCache is empty") from None
        return (key, self.pop(key))
    
    def update(self, other):
        for key, value in other.items():
            self[key] = value
    
    def _evict_if_needed(self):
        while len(self.data) > self.maxsize:
            # Evict most recently used item (last in order)
            self.pop(next(iter(self.order)))


class TestMRUCacheInit:
    """Tests for MRUCache.__init__"""
    
    def test_init_deprecation_warning(self):
        """Test that __init__ emits a deprecation warning."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
    
    def test_init_maxsize_zero(self):
        """Test initialization with maxsize=0."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=0)
        assert cache.maxsize == 0
        assert cache.currsize == 0
        assert len(cache) == 0
    
    def test_init_maxsize_one(self):
        """Test initialization with maxsize=1."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=1)
        assert cache.maxsize == 1
        assert cache.currsize == 0
    
    def test_init_maxsize_large(self):
        """Test initialization with large maxsize."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=10000)
        assert cache.maxsize == 10000
        assert cache.currsize == 0


class TestMRUCacheGetItem:
    """Tests for MRUCache.__getitem__"""
    
    def test_getitem_existing_key_updates_order(self):
        """Test that getting an existing key marks it as most recently used."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # Get 'a' which should move it to MRO position
        _ = cache["a"]
        
        # Now evict - 'c' should be evicted first (most recently added among b,c)
        # After accessing 'a', order should be: a (MRO), b, c (LRO)
        # So evicting LRO gives us c
        cache["d"] = 4  # Should evict c
        
        assert "c" not in cache
        assert "a" in cache
        assert "b" in cache
        assert "d" in cache
    
    def test_getitem_nonexistent_key_raises(self):
        """Test that getting a non-existent key raises KeyError."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        with pytest.raises(KeyError):
            _ = cache["nonexistent"]
    
    def test_getitem_missing_not_added(self):
        """Test that __missing__ doesn't add item to cache on KeyError."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            
            class CustomCache(MRUCache):
                def __missing__(self, key):
                    # This should never be called for regular operations
                    raise RuntimeError("__missing__ called")
            
            cache = CustomCache(maxsize=3)
            with pytest.raises(KeyError):
                _ = cache["test"]
    
    def test_getitem_preserves_other_keys(self):
        """Test that getting one key doesn't affect other keys."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=10)
        
        for i in range(5):
            cache[f"key{i}"] = i
        
        # Access key2 multiple times
        for _ in range(3):
            _ = cache["key2"]
        
        # All keys should still be present
        for i in range(5):
            assert f"key{i}" in cache


class TestMRUCacheSetItem:
    """Tests for MRUCache.__setitem__"""
    
    def test_setitem_existing_key_moves_to_front(self):
        """Test that setting an existing key moves it to MRO position."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # Update 'a' - should move to MRO
        cache["a"] = 10
        
        # Evict - 'c' should be evicted first
        cache["d"] = 4
        
        assert "c" not in cache
        assert "a" in cache
    
    def test_setitem_new_key_adds_at_front(self):
        """Test that setting a new key adds it at MRO position."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        cache["a"] = 1
        cache["b"] = 2
        
        # Add new key 'c'
        cache["c"] = 3
        
        # 'c' should be MRO, 'b' should be LRO
        cache["d"] = 4  # Should evict 'b' (LRO)
        
        assert "b" not in cache
        assert "c" in cache
        assert "d" in cache
    
    def test_setitem_evicts_when_full(self):
        """Test that setitem evicts when cache is full."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=2)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3  # Should evict 'a' (MRO since nothing accessed)
        
        assert "a" not in cache
        assert "b" in cache
        assert "c" in cache
    
    def test_setitem_overwrites_value(self):
        """Test that setitem overwrites the value correctly."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        
        cache["key"] = "original"
        cache["key"] = "updated"
        
        assert cache["key"] == "updated"


class TestMRUCacheDelItem:
    """Tests for MRUCache.__delitem__"""
    
    def test_delitem_removes_from_order(self):
        """Test that delitem removes key from order tracking."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        del cache["b"]
        
        assert "b" not in cache
        assert "a" in cache
        assert "c" in cache
    
    def test_delitem_nonexistent_key_raises(self):
        """Test that deleting a non-existent key raises KeyError."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        with pytest.raises(KeyError):
            del cache["nonexistent"]


class TestMRUCachePopItem:
    """Tests for MRUCache.popitem"""
    
    def test_popitem_returns_mru_pair(self):
        """Test that popitem returns the most recently used item."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # 'c' should be MRO (nothing accessed yet)
        key, value = cache.popitem()
        
        assert key == "c"
        assert value == 3
    
    def test_popitem_with_access_pattern(self):
        """Test that popitem respects access pattern."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # Access 'a' to make it MRO
        _ = cache["a"]
        
        # Now 'c' should be LRO
        key, value = cache.popitem()
        
        assert key == "c"
        assert value == 3
    
    def test_popitem_empty_cache_raises(self):
        """Test that popitem on empty cache raises KeyError."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        with pytest.raises(KeyError):
            cache.popitem()
    
    def test_popitem_removes_from_cache(self):
        """Test that popitem actually removes the item."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        cache["a"] = 1
        cache["b"] = 2
        
        cache.popitem()
        
        assert "a" not in cache
        assert "b" not in cache
        assert len(cache) == 0


class TestMRUCacheUpdate:
    """Tests for MRUCache.__update"""
    
    def test_update_multiple_keys(self):
        """Test updating with multiple key-value pairs."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=5)
        
        cache.update({"a": 1, "b": 2, "c": 3})
        
        assert cache["a"] == 1
        assert cache["b"] == 2
        assert cache["c"] == 3
    
    def test_update_evicts_when_full(self):
        """Test that update handles eviction when cache is full."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=2)
        
        cache["existing"] = 99
        
        cache.update({"a": 1, "b": 2})  # Should evict 'existing'
        
        assert "existing" not in cache
        assert "a" in cache
        assert "b" in cache


class TestMRUCacheEvictionOrder:
    """Tests for MRUCache eviction order under various scenarios."""
    
    def test_evict_lro_without_access(self):
        """Test that LRO is evicted when no access has occurred."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # Order: a (LRO), b, c (MRO)
        cache.popitem()  # Evicts c
        
        # Order: a (LRO), b
        cache.popitem()  # Evicts b
        
        # Only 'a' remains
        assert list(cache.keys()) == ["a"]
    
    def test_evict_mru_after_access(self):
        """Test that after access, MRO is evicted."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # Access 'a' to make it MRO
        _ = cache["a"]
        
        # Order: b (LRO), c, a (MRO)
        cache.popitem()  # Evicts a
        
        assert "a" not in cache
        assert "b" in cache
        assert "c" in cache
    
    def test_cycle_through_all_items(self):
        """Test cycling through all items makes them equally accessible."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=3)
        
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        
        # Cycle through each item
        for key in ["a", "b", "c"]:
            _ = cache[key]
        
        # All have been accessed, so order depends on last access
        # Last was 'c', so it's MRO
        cache.popitem()  # Evicts c
        
        assert "c" not in cache
        assert "a" in cache
        assert "b" in cache


class TestMRUCacheWithHypothesis:
    """Hypothesis-based tests for MRUCache correctness."""
    
    @given(st.integers(min_value=1, max_value=20), 
           st.lists(st.integers(), min_size=1, max_size=30))
    @settings(max_examples=50)
    def test_reference_consistency_insert_only(self, maxsize, ops):
        """Test that MRUCache behaves like reference implementation for insert-only sequences."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            mru = MRUCache(maxsize=maxsize)
        
        ref = ReferenceMRUCache(maxsize=maxsize)
        
        for op in ops:
            mru[op] = op * 10
            ref[op] = op * 10
        
        # Check that both caches have same contents
        assert set(mru.keys()) == set(ref.keys())
        for k in mru:
            assert mru[k] == ref[k]
    
    @given(st.integers(min_value=1, max_value=20),
           st.lists(st.integers(), min_size=1, max_size=30))
    @settings(max_examples=50)
    def test_reference_consistency_operations(self, maxsize, ops):
        """Test that MRUCache behaves like reference for mixed operations."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            mru = MRUCache(maxsize=maxsize)
        
        ref = ReferenceMRUCache(maxsize=maxsize)
        
        for op in ops:
            if op >= 0:
                mru[op] = op * 10
                ref[op] = op * 10
            elif op < 0 and -op in mru:
                del mru[-op]
                del ref[-op]
            elif op < 0 and -op in ref:
                # Pop item from ref
                if ref:
                    _, _ = ref.popitem()
                # For mru, just skip or do something safe
                pass
        
        # Final state comparison
        assert set(mru.keys()) == set(ref.keys())
        for k in mru:
            assert mru[k] == ref[k]
    
    @given(st.integers(min_value=1, max_value=50))
    @settings(max_examples=30)
    def test_eviction_boundary(self, maxsize):
        """Test eviction happens exactly at boundary."""
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            cache = MRUCache(maxsize=maxsize)
        
        # Insert exactly maxsize items
        for i in range(maxsize):
            cache[i] = i
        
        assert len(cache) == maxsize
        
        # Insert one more - should evict
        cache[maxsize] = maxsize
        
        assert len(cache) == maxsize
        assert maxsize in cache  # The new item should be there
        assert 0 not in cache  # First item (LRO) should be evicted
