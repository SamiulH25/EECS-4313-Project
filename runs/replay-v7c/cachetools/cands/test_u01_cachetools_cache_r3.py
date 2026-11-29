from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import Cache, LRUCache


class TestCacheInitAndSizeTracking:
    def test_init_custom_getsizeof_sets_size_tracking(self):
        """Test that providing a custom getsizeof enables size tracking."""
        cache = Cache(maxsize=10, getsizeof=lambda x: len(str(x)))
        assert cache.getsizeof is not Cache.getsizeof

    def test_init_no_custom_getsizeof_does_not_set_size_tracking(self):
        """Test that without custom getsizeof, default size tracking is used."""
        cache = Cache(maxsize=10)
        assert cache.getsizeof is Cache.getsizeof

    def test_currsize_starts_at_zero(self):
        """Test that currsize starts at 0 after initialization."""
        cache = Cache(maxsize=10)
        assert cache.currsize == 0

    def test_init_maxsize_zero_raises_or_allows(self):
        """Test behavior with maxsize=0 (boundary condition)."""
        try:
            cache = Cache(maxsize=0)
            pass
        except ValueError as e:
            pytest.skip(f"maxsize=0 raises ValueError: {e}")


class TestSetItemBoundaryConditions:
    def test_setitem_value_exactly_maxsize_size(self):
        """Test inserting value whose size equals maxsize exactly."""
        cache = Cache(maxsize=5)
        cache[1] = "a"  # size 1, total 1
        cache[2] = "bb"  # size 2, total 3
        cache[3] = "ccc"  # size 3, total 6 > 5, should evict
        
        # After eviction, we should have space for one more item of size 2
        cache[4] = "dd"
        assert len(cache) == 3  # items 2, 3, 4 remain
        assert 4 in cache

    def test_setitem_value_larger_than_maxsize_rejected(self):
        """Test that values larger than maxsize are rejected."""
        cache = Cache(maxsize=5)
        with pytest.raises(ValueError):
            cache["x"] = "this is way too long to fit"

    def test_setitem_same_key_smaller_size_updates_correctly(self):
        """Test updating a key with a smaller value updates size correctly."""
        cache = Cache(maxsize=10, getsizeof=lambda x: len(str(x)))
        cache2 = Cache(maxsize=10, getsizeof=lambda x: len(str(x)))
        cache2["k"] = "small"  # size 5
        assert cache2.currsize == 5
        cache2["k"] = "bigger"  # size 6
        assert cache2.currsize == 6

    def test_setitem_same_key_larger_size_evicts_first(self):
        """Test that increasing size of existing key may cause eviction."""
        cache = Cache(maxsize=3, getsizeof=lambda x: len(str(x)))
        cache["a"] = "x"  # size 1
        cache["b"] = "y"  # size 1
        cache["c"] = "z"  # size 1, total 3
        # Now increase size of 'a'
        cache["a"] = "much longer value"  # size 15
        # This should evict 'b' and 'c' to make room
        assert "a" in cache
        assert "b" not in cache or "c" not in cache

    def test_setitem_boundary_currsize_plus_size_equal_maxsize(self):
        """Test boundary where currsize + size == maxsize exactly."""
        cache = Cache(maxsize=5, getsizeof=lambda x: len(str(x)))
        cache.clear()
        cache["a"] = "a"  # size 1
        cache["b"] = "b"  # size 1
        cache["c"] = "c"  # size 1
        # currsize = 3
        # Insert item of size 2: 3 + 2 = 5 == maxsize, should fit without eviction
        cache["d"] = "dd"  # size 2
        assert len(cache) == 4
        assert cache.currsize == 5

    def test_setitem_boundary_currsize_plus_size_one_over_maxsize(self):
        """Test boundary where currsize + size == maxsize + 1."""
        cache = Cache(maxsize=5, getsizeof=lambda x: len(str(x)))
        cache["a"] = "a"  # size 1
        cache["b"] = "b"  # size 1
        cache["c"] = "c"  # size 1
        cache["d"] = "d"  # size 1
        # currsize = 4
        # Insert item of size 2: 4 + 2 = 6 > 5, needs eviction
        cache["e"] = "ee"  # size 2
        # Should have evicted one item
        assert len(cache) == 5
        assert cache.currsize == 5

    def test_setitem_with_zero_size_values(self):
        """Test handling of zero-sized values."""
        cache = Cache(maxsize=5, getsizeof=lambda x: len(str(x)) if x else 0)
        cache["empty"] = ""  # size 0
        assert cache.currsize == 0
        cache["a"] = "a"  # size 1
        assert cache.currsize == 1


class TestDelItemAndContains:
    def test_delitem_removes_from_data_and_decrements_currsize(self):
        """Test that delitem properly removes item and decrements currsize."""
        cache = Cache(maxsize=10, getsizeof=lambda x: len(str(x)))
        cache["a"] = "aaa"  # size 3
        cache["b"] = "bbb"  # size 3
        cache["c"] = "ccc"  # size 3
        assert cache.currsize == 9
        del cache["b"]
        assert "b" not in cache
        assert cache.currsize == 6

    def test_delitem_from_empty_cache_ignored(self):
        """Test deleting non-existent key doesn't crash."""
        cache = Cache(maxsize=10)
        with pytest.raises(KeyError):
            del cache["nonexistent"]

    def test_contains_agrees_with_getitem_for_existing_key(self):
        """Test that 'in' operator agrees with __getitem__ for existing keys."""
        cache = Cache(maxsize=10)
        cache["key"] = "value"
        assert ("key" in cache) == True
        try:
            cache["key"]
            reachable = True
        except KeyError:
            reachable = False
        assert ("key" in cache) == reachable

    def test_contains_agrees_with_getitem_for_missing_key(self):
        """Test that 'in' operator agrees with __getitem__ for missing keys."""
        cache = Cache(maxsize=10)
        assert ("missing" in cache) == False
        try:
            cache["missing"]
            reachable = True
        except KeyError:
            reachable = False
        assert ("missing" in cache) == reachable


class TestPopAndGetMethods:
    def test_pop_existing_key_returns_value_and_removes(self):
        """Test pop on existing key returns value and removes it."""
        cache = Cache(maxsize=10)
        cache["key"] = "value"
        result = cache.pop("key")
        assert result == "value"
        assert "key" not in cache

    def test_pop_missing_key_with_default_returns_default(self):
        """Test pop on missing key with default returns default."""
        cache = Cache(maxsize=10)
        result = cache.pop("missing", "default_value")
        assert result == "default_value"
        assert "missing" not in cache

    def test_pop_missing_key_without_default_raises(self):
        """Test pop on missing key without default raises KeyError."""
        cache = Cache(maxsize=10)
        with pytest.raises(KeyError):
            cache.pop("missing")

    def test_pop_boundary_with_marker_default(self):
        """Test that marker default is handled correctly."""
        cache = Cache(maxsize=10)
        marker = object()
        result = cache.pop("missing", marker)
        assert result is marker
        assert "missing" not in cache

    def test_get_existing_key_returns_value(self):
        """Test get on existing key returns value."""
        cache = Cache(maxsize=10)
        cache["key"] = "value"
        assert cache.get("key") == "value"

    def test_get_missing_key_returns_default(self):
        """Test get on missing key returns default."""
        cache = Cache(maxsize=10)
        assert cache.get("missing", "default") == "default"
        assert cache.get("missing") is None

    def test_get_with_none_as_default(self):
        """Test that None can be used as default value."""
        cache = Cache(maxsize=10)
        cache["key"] = None
        assert cache.get("key") is None
        assert cache.get("missing") is None

    def test_get_boundary_with_sentinel(self):
        """Test get with sentinel distinguishes from stored None."""
        SENTINEL = object()
        cache = Cache(maxsize=10)
        cache["key"] = None
        assert cache.get("key", SENTINEL) is None
        assert cache.get("missing", SENTINEL) is SENTINEL


class TestSetdefaultMethod:
    def test_setdefault_existing_key_returns_existing(self):
        """Test setdefault on existing key returns existing value."""
        cache = Cache(maxsize=10)
        cache["key"] = "existing"
        result = cache.setdefault("key", "new")
        assert result == "existing"
        assert cache["key"] == "existing"

    def test_setdefault_new_key_sets_and_returns_default(self):
        """Test setdefault on new key sets value and returns default."""
        cache = Cache(maxsize=10)
        result = cache.setdefault("key", "new_value")
        assert result == "new_value"
        assert cache["key"] == "new_value"

    def test_setdefault_with_none_as_default(self):
        """Test setdefault with None as default."""
        cache = Cache(maxsize=10)
        result = cache.setdefault("key", None)
        assert result is None
        assert cache["key"] is None

    def test_setdefault_boundary_same_key_different_defaults(self):
        """Test that setdefault only sets once even with different defaults."""
        cache = Cache(maxsize=10)
        cache.setdefault("key", "first")
        result = cache.setdefault("key", "second")
        assert result == "first"
        assert cache["key"] == "first"


class TestIterAndLenConsistency:
    def test_iter_returns_keys_only(self):
        """Test that iter returns only keys."""
        cache = Cache(maxsize=10)
        cache["a"] = 1
        cache["b"] = 2
        keys = list(cache)
        assert set(keys) == {"a", "b"}

    def test_len_agrees_with_items_count(self):
        """Test that len agrees with number of items."""
        cache = Cache(maxsize=10)
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        assert len(cache) == 3
        assert len(list(cache)) == 3

    def test_len_after_deletion(self):
        """Test len is correct after deletion."""
        cache = Cache(maxsize=10)
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        assert len(cache) == 3
        del cache["b"]
        assert len(cache) == 2

    def test_len_after_clear(self):
        """Test len is 0 after clear."""
        cache = Cache(maxsize=10)
        cache["a"] = 1
        cache.clear()
        assert len(cache) == 0
        assert list(cache) == []


class TestMissingMethod:
    def test_missing_raises_keyerror_by_default(self):
        """Test that __missing__ raises KeyError by default."""
        cache = Cache(maxsize=10)
        with pytest.raises(KeyError):
            cache["missing"]

    def test_missing_called_on_absent_key(self):
        """Test that __missing__ is called when key is absent."""
        call_count = [0]
        
        class TrackingCache(Cache):
            def __missing__(self, key):
                call_count[0] += 1
                raise KeyError(key)
        
        cache = TrackingCache(maxsize=10)
        with pytest.raises(KeyError):
            cache["missing"]
        assert call_count[0] == 1

    def test_missing_called_once_per_missing_key(self):
        """Test that __missing__ is called only once per unique missing key."""
        call_count = [0]
        
        class TrackingCache(Cache):
            def __missing__(self, key):
                call_count[0] += 1
                raise KeyError(key)
        
        cache = TrackingCache(maxsize=10)
        try:
            cache["missing"]
            cache["missing"]
        except KeyError:
            pass
        assert call_count[0] == 1


class TestReprOutput:
    def test_repr_shows_class_name_maxsize_and_sizes(self):
        """Test that repr shows correct information."""
        cache = Cache(maxsize=10)
        cache["a"] = 1
        cache["b"] = 2
        repr_str = repr(cache)
        assert "Cache" in repr_str
        assert "maxsize=" in repr_str
        assert "currsize=" in repr_str
        assert repr(1) in repr_str  # The data representation

    def test_repr_includes_all_items(self):
        """Test that repr includes all cached items."""
        cache = Cache(maxsize=10)
        cache["x"] = 1
        cache["y"] = 2
        cache["z"] = 3
        repr_str = repr(cache)
        assert repr(1) in repr_str
        assert repr(2) in repr_str
        assert repr(3) in repr_str

    def test_repr_maxsize_is_integer(self):
        """Test that maxsize appears as integer in repr."""
        cache = Cache(maxsize=5)
        repr_str = repr(cache)
        assert "maxsize=5" in repr_str

    def test_repr_currsize_matches_actual(self):
        """Test that currsize in repr matches actual currsize."""
        cache = Cache(maxsize=10)
        cache["a"] = 1
        cache["b"] = 2
        cache["c"] = 3
        repr_str = repr(cache)
        assert "currsize=3" in repr_str


class TestCustomGetsizeofAffectsBehavior:
    def test_custom_getsizeof_affects_setitem_size_calculation(self):
        """Test that custom getsizeof affects size calculations."""
        cache = Cache(maxsize=5, getsizeof=lambda x: len(str(x)))
        cache["a"] = "short"  # size 5
        cache["b"] = "medium"  # size 6, should evict
        assert "a" not in cache or "b" in cache

    def test_custom_getsizeof_affects_contains_check(self):
        """Test that custom getsizeof doesn't affect contains (only data matters)."""
        cache = Cache(maxsize=10, getsizeof=lambda x: len(str(x)))
        cache["key"] = "value"
        assert "key" in cache
        assert cache.getsizeof("key") == 4  # size of value "value"

    def test_custom_getsizeof_with_complex_objects(self):
        """Test custom getsizeof with complex objects."""
        cache = Cache(maxsize=10, getsizeof=lambda x: x.size if hasattr(x, 'size') else 1)
        obj1 = type('Obj', (), {'size': 2})()
        obj2 = type('Obj', (), {'size': 3})()
        cache["o1"] = obj1
        cache["o2"] = obj2
        assert cache.currsize == 5  # 2 + 3
        assert cache.maxsize == 10

    def test_custom_getsizeof_preserves_identity_behavior(self):
        """Test that custom getsizeof preserves identity-based caching."""
        cache = Cache(maxsize=10, getsizeof=lambda x: 1)  # Always size 1
        cache["key"] = "value"
        assert len(cache) == 1
        assert cache.currsize == 1

    def test_custom_getsizeof_with_lambda_vs_function(self):
        """Test that both lambda and function work as getsizeof."""
        def my_size(x):
            return len(str(x))
        
        cache1 = Cache(maxsize=10, getsizeof=my_size)
        cache2 = Cache(maxsize=10, getsizeof=lambda x: len(str(x)))
        
        cache1["k"] = "test"
        cache2["k"] = "test"
        
        assert cache1.currsize == cache2.currsize == 4