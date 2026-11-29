from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import Cache


class TestCacheBase:
    """Tests for the base Cache class focusing on risk points."""

    def test_init_currsize_is_exactly_zero(self):
        """L54: currsize must be exactly 0 after init with default getsizeof."""
        c = Cache(maxsize=10)
        assert c.currsize == 0, "currsize should be exactly 0"

    def test_init_with_custom_getsizeof_sets_marker(self):
        """L51: custom getsizeof should set __size dict to track sizes."""
        def my_size(v):
            return len(str(v))
        c = Cache(maxsize=10, getsizeof=my_size)
        # After setting a value, __size should have an entry
        c[1] = "hello"
        assert hasattr(c, '_Cache__size')
        assert '1' in c._Cache__size or '1' in c.__dict__.get('_Cache__size', {})

    def test_setitem_size_equal_maxsize_no_eviction(self):
        """L74, L77: size == maxsize should NOT trigger eviction."""
        c = Cache(maxsize=5, getsizeof=lambda v: 1)
        c[1] = 1  # size=1
        c[2] = 2  # size=2
        c[3] = 3  # size=3
        c[4] = 4  # size=4
        c[5] = 5  # size=5, total=5 == maxsize
        assert len(c) == 5
        assert c.currsize == 5
        # Adding one more (size=1) would make it 6 > 5, so it should evict
        c[6] = 6
        assert len(c) == 5
        assert c.currsize == 5

    def test_setitem_size_greater_than_maxsize_raises(self):
        """L74: value size > maxsize should raise ValueError."""
        c = Cache(maxsize=5, getsizeof=lambda v: 10)
        with pytest.raises(ValueError, match="value too large"):
            c[1] = "x" * 10

    def test_setitem_boundary_size_equals_maxsize_single_item(self):
        """L74, L77: single item with size equal to maxsize should fit."""
        c = Cache(maxsize=10, getsizeof=lambda v: 10)
        c[1] = "x" * 10
        assert len(c) == 1
        assert c.currsize == 10

    def test_setitem_boundary_size_plus_one_exceeds_maxsize(self):
        """L77: adding one more than maxsize should evict and then fail if still over."""
        c = Cache(maxsize=10, getsizeof=lambda v: 10)
        c[1] = "x" * 10  # fits
        c[2] = "y" * 10  # evicts key 1, now at size 10
        c[3] = "z" * 10  # evicts key 2, now at size 10
        c[4] = "w" * 10  # evicts key 3, now at size 10
        # Now trying to add another item of size 10 would require 11 > 10
        # But wait, we need to check what happens when we try to add something larger
        with pytest.raises(ValueError, match="value too large"):
            c[5] = "v" * 20  # size 20 > maxsize 10

    def test_setitem_same_key_update_size_increase(self):
        """L76, L80, L85: updating existing key with larger size should increase currsize."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        c[1] = "a"  # size 1
        assert c.currsize == 1
        c[1] = "bb"  # size 2, diff = +1
        assert c.currsize == 2
        c[1] = "ccc"  # size 3, diff = +1
        assert c.currsize == 3

    def test_setitem_same_key_update_size_decrease(self):
        """L76, L80, L85: updating existing key with smaller size should decrease currsize."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        c[1] = "aaa"  # size 3
        assert c.currsize == 3
        c[1] = "b"  # size 1, diff = -2
        assert c.currsize == 1

    def test_setitem_same_key_update_size_same(self):
        """L76, L80, L85: updating existing key with same size should not change currsize."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        c[1] = "aa"  # size 2
        assert c.currsize == 2
        c[1] = "bb"  # size 2, diff = 0
        assert c.currsize == 2

    def test_delitem_updates_currsize_correctly(self):
        """L90: deleting item should decrease currsize by its size."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        c[1] = "a"
        c[2] = "b"
        c[3] = "c"
        assert c.currsize == 3
        del c[2]
        assert c.currsize == 2
        del c[1]
        assert c.currsize == 1

    def test_contains_agrees_with_getitem_at_boundary(self):
        """L93, L105: 'in' operator should agree with getitem at boundary."""
        c = Cache(maxsize=10, getsizeof=lambda v: 1)
        c[1] = "x"
        c[2] = "y"
        c[3] = "z"
        
        # Test keys that exist
        for k in [1, 2, 3]:
            assert (k in c) == True
            assert c.get(k) is not None
        
        # Test keys that don't exist
        for k in [4, 5, 99]:
            assert (k in c) == False
            assert c.get(k) is None

    def test_get_returns_default_when_missing(self):
        """L105: get() should return default when key missing."""
        c = Cache(maxsize=10)
        result = c.get(999, "default_value")
        assert result == "default_value"
        assert 999 not in c

    def test_pop_with_explicit_default(self):
        """L114: pop with explicit default should not raise and not add to cache."""
        c = Cache(maxsize=10)
        result = c.pop(999, "my_default")
        assert result == "my_default"
        assert 999 not in c

    def test_setdefault_existing_key(self):
        """L121: setdefault on existing key should return current value."""
        c = Cache(maxsize=10)
        c[1] = "original"
        result = c.setdefault(1, "new_value")
        assert result == "original"
        assert c[1] == "original"

    def test_iter_len_consistency(self):
        """Test that iteration length matches len()."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        for i in range(10):
            c[i] = i
        assert len(c) == 10
        items = list(c)
        assert len(items) == 10
        assert set(items) == {i for i in range(10)}

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_differential_random_operations(self, values):
        """Differential test: compare Cache behavior against reference model."""
        cache = Cache(maxsize=10, getsizeof=lambda v: 1)
        
        ref_data = {}
        ref_size = 0
        ref_maxsize = 10
        
        seen_keys = set()
        for val in values:
            key = val
            
            # Try to get
            if key in cache:
                pass  # hit, nothing changes
            else:
                # miss - might call __missing__ but we don't override it
                pass
            
            # Set
            cache[key] = val
            ref_data[key] = val
            ref_size += 1
            while ref_size > ref_maxsize:
                # Evict least recently used (first inserted among oldest)
                if ref_data:
                    first_key = next(iter(ref_data))
                    del ref_data[first_key]
                    ref_size -= 1
            
            # Check consistency
            assert len(cache) == len(ref_data), f"len mismatch after inserting {val}: cache={len(cache)}, ref={len(ref_data)}"
            assert cache.currsize == ref_size, f"currsize mismatch: cache={cache.currsize}, ref={ref_size}"
            
            # Verify all keys are present
            for k in ref_data:
                assert k in cache, f"Key {k} missing from cache"
                assert cache[k] == ref_data[k], f"Value mismatch for key {k}"

    @given(st.lists(st.integers(-50, 50), min_size=0, max_size=50))
    def test_multiple_setitem_updates_currsize(self, values):
        """Test currsize updates correctly through multiple operations."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        expected_size = 0
        
        for val in values:
            # Get (doesn't change size)
            if val in c:
                pass
            
            # Set
            c[val] = val
            expected_size += 1
            while expected_size > 100:
                expected_size -= 1
            
            # Verify
            assert c.currsize == expected_size, f"After inserting {val}, expected size {expected_size}, got {c.currsize}"

    @given(st.lists(st.integers(-20, 20), min_size=0, max_size=20))
    def test_repr_shows_correct_currsize(self, values):
        """Test that repr shows correct currsize."""
        c = Cache(maxsize=100, getsizeof=lambda v: 1)
        for val in values:
            c[val] = val
        expected_size = min(len(values), 100)
        assert c.currsize == expected_size
        repr_str = repr(c)
        # Check that currsize appears in repr and matches
        assert str(expected_size) in repr_str, f"repr should contain currsize={expected_size}, got {repr_str}"
