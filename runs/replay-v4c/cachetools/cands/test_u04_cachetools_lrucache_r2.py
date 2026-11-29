from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict

from cachetools import LRUCache


class ReferenceLRU(OrderedDict):
    """Reference implementation of LRU cache using plain OrderedDict."""
    
    def __init__(self, maxsize, getsizeof=None):
        super().__init__()
        self.maxsize = maxsize
        self.getsizeof = getsizeof or (lambda x: 1)
        self._size = 0
    
    @property
    def currsize(self):
        return len(self)
    
    def __setitem__(self, key, value):
        if key in self:
            self.move_to_end(key)
        else:
            if self._size >= self.maxsize and self.maxsize > 0:
                self.popitem(last=False)
            super().__setitem__(key, value)
            self._size += 1
    
    def __getitem__(self, key):
        if key not in self:
            raise KeyError(key)
        self.move_to_end(key)
        return super().__getitem__(key)
    
    def __delitem__(self, key):
        super().__delitem__(key)
        self._size -= 1
    
    def popitem(self):
        try:
            return super().popitem(last=False)
        except KeyError:
            raise KeyError("LRUCache is empty") from None
    
    def __contains__(self, key):
        return key in super().__iter__()


def make_cache(maxsize, getsizeof=None):
    return LRUCache(maxsize, getsizeof)


def make_ref(maxsize, getsizeof=None):
    return ReferenceLRU(maxsize, getsizeof)


class TestRiskPoint_L211:
    """Test risk point at line 211: `if key in self` check."""
    
    def test_get_missing_key_does_not_update_order(self):
        """Getting a missing key should not add it to the cache."""
        cache = make_cache(5)
        
        # First access - missing, should not be added
        with pytest.raises(KeyError):
            cache['nonexistent']
        
        # Check that 'nonexistent' was never added
        assert 'nonexistent' not in cache
        assert len(cache) == 0
        
        # Now add something real
        cache['a'] = 1
        assert len(cache) == 1
        assert list(cache.keys()) == ['a']
        
        # Try to get missing again
        with pytest.raises(KeyError):
            cache['nonexistent']
        
        # Still only 'a' in cache
        assert list(cache.keys()) == ['a']
    
    def test_get_existing_key_updates_order(self):
        """Getting an existing key should update its position (move to end)."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Access 'a' which is at the front
        _ = cache['a']
        
        # After getting 'a', it should be at the end
        keys = list(cache.keys())
        assert keys[-1] == 'a'
        assert keys[0] in ('b', 'c')
    
    def test_get_with_missing_then_add_same_key(self):
        """When we miss then add a key, it should behave like a new insertion."""
        cache = make_cache(5)
        
        # Try to get missing key
        with pytest.raises(KeyError):
            cache['x']
        
        # Add a key with same name
        cache['x'] = 999
        
        # Should have exactly one entry
        assert len(cache) == 1
        assert cache['x'] == 999
        assert list(cache.keys()) == ['x']
    
    def test_setitem_on_missing_key_is_new_insertion(self):
        """Setting a key that doesn't exist should be treated as new insertion."""
        cache = make_cache(5)
        
        # Set a missing key
        cache['new'] = 1
        
        # Should be at the end (most recently used)
        assert list(cache.keys()) == ['new']
        
        # Add another
        cache['older'] = 2
        
        # 'new' should still be more recently used than 'older'
        assert list(cache.keys()) == ['older', 'new']
    
    def test_setitem_on_existing_key_moves_to_end(self):
        """Setting an existing key should move it to most recently used position."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Update 'a' which is at the front
        cache['a'] = 10
        
        # 'a' should now be at the end
        keys = list(cache.keys())
        assert keys[-1] == 'a'


class TestRiskPoint_L228:
    """Test risk point at line 228: empty cache error message."""
    
    def test_popitem_empty_raises_keyerror(self):
        """Popitem on empty cache should raise KeyError."""
        cache = make_cache(5)
        
        with pytest.raises(KeyError) as excinfo:
            cache.popitem()
        
        # The exact error message format
        assert "LRUCache is empty" in str(excinfo.value)
    
    def test_popitem_non_empty_returns_lru(self):
        """Popitem should return the least recently used item."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Pop should return 'a' (first inserted)
        key, value = cache.popitem()
        assert key == 'a'
        assert value == 1
        assert len(cache) == 2
    
    def test_popitem_single_element(self):
        """Popitem on single element should return that element."""
        cache = make_cache(5)
        cache['only'] = 1
        
        key, value = cache.popitem()
        assert key == 'only'
        assert value == 1
        assert len(cache) == 0


class TestBoundaryConditions:
    """Tests for boundary conditions."""
    
    def test_init_maxsize_zero(self):
        """Cache with maxsize=0 should reject all insertions."""
        cache = make_cache(0)
        
        with pytest.raises(KeyError):
            cache['a'] = 1
        
        assert len(cache) == 0
    
    def test_init_maxsize_one(self):
        """Cache with maxsize=1 should evict immediately on second insertion."""
        cache = make_cache(1)
        cache['a'] = 1
        
        assert len(cache) == 1
        assert cache['a'] == 1
        
        cache['b'] = 2
        
        assert len(cache) == 1
        assert 'a' not in cache
        assert 'b' in cache
        assert cache['b'] == 2
    
    def test_exact_fill_no_eviction(self):
        """Adding item when cache is exactly full should work."""
        cache = make_cache(5)
        
        for i in range(5):
            cache[f'key{i}'] = i
        
        assert len(cache) == 5
        
        # Adding one more should trigger eviction
        cache['extra'] = 6
        
        assert len(cache) == 5
        assert 'key0' not in cache  # Oldest should be evicted
        assert 'extra' in cache
    
    def test_delete_from_full_cache(self):
        """Deleting from full cache should allow new insertion without eviction."""
        cache = make_cache(5)
        
        for i in range(5):
            cache[f'key{i}'] = i
        
        del cache['key0']
        
        # Now space is available
        cache['new'] = 999
        
        assert len(cache) == 5
        assert 'new' in cache


class TestCrossMethodConsistency:
    """Tests ensuring consistency across different methods."""
    
    def test_contains_vs_in_operator(self):
        """'in' operator and __contains__ should agree."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        
        assert 'a' in cache
        assert 'b' in cache
        assert 'c' not in cache
        assert 'd' not in cache
    
    def test_get_vs_item_access_consistency(self):
        """get() and [] should have consistent behavior."""
        cache = make_cache(5)
        cache['a'] = 1
        
        assert cache.get('a') == 1
        assert cache['a'] == 1
        
        # Missing key
        assert cache.get('missing') is None
        with pytest.raises(KeyError):
            cache['missing']
    
    def test_setdefault_preserves_order(self):
        """setdefault should maintain LRU order correctly."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        
        # setdefault on existing key should move it to end
        result = cache.setdefault('a', 999)
        assert result == 1
        
        keys = list(cache.keys())
        assert keys[-1] == 'a'
    
    def test_setdefault_on_missing(self):
        """setdefault on missing key should add it."""
        cache = make_cache(5)
        
        result = cache.setdefault('new', 100)
        assert result == 100
        assert 'new' in cache
        assert cache['new'] == 100


class TestDifferentialModelBased:
    """Hypothesis-based tests comparing against reference implementation."""
    
    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=20))
    def test_random_operations_match_reference(self, operations):
        """Random sequence of operations should produce same result as reference."""
        cache = make_cache(5)
        ref = make_ref(5)
        
        # Initialize both with same data
        for k, v in zip(range(5), range(5)):
            cache[k] = v
            ref[k] = v
        
        for op in operations:
            if op < 0:
                # Delete operation
                key = abs(op) % 5
                if key in cache:
                    del cache[key]
                    del ref[key]
            elif op == 0:
                # Get operation
                key = abs(op + 1) % 5
                if key in cache:
                    _ = cache[key]
                    _ = ref[key]
            elif op == 1:
                # Set operation
                key = abs(op + 1) % 5
                val = abs(op + 10)
                cache[key] = val
                ref[key] = val
            elif op == 2:
                # Pop operation
                if len(cache) > 0:
                    c_key, c_val = cache.popitem()
                    r_key, r_val = ref.popitem()
                    assert c_key == r_key
                    assert c_val == r_val
        
        # Final state should match
        assert dict(cache) == dict(ref)
        assert list(cache.keys()) == list(ref.keys())
    
    @given(st.integers(min_value=1, max_value=100))
    def test_large_sequence_matches_reference(self, num_ops):
        """Large sequence of random operations should match reference."""
        cache = make_cache(10)
        ref = make_ref(10)
        
        # Fill both caches
        for i in range(10):
            cache[i] = i * 2
            ref[i] = i * 2
        
        ops = [random.randint(0, 2) for _ in range(num_ops)]
        
        for op in ops:
            if op == 0:
                key = random.randint(0, 9)
                if key in cache:
                    _ = cache[key]
                    _ = ref[key]
            elif op == 1:
                key = random.randint(0, 9)
                val = random.randint(0, 100)
                cache[key] = val
                ref[key] = val
            elif op == 2:
                if len(cache) > 0:
                    cache.popitem()
                    ref.popitem()
        
        assert dict(cache) == dict(ref)


# Need to import random for the hypothesis test
import random

random.seed(42)


class TestOrderPreservation:
    """Tests specifically about LRU order preservation."""
    
    def test_access_moves_to_end(self):
        """Accessing a key moves it to most recently used position."""
        cache = make_cache(5)
        cache['z'] = 1
        cache['y'] = 2
        cache['x'] = 3
        
        # Access 'z' which is at the front
        _ = cache['z']
        
        # Order should be y, x, z (z moved to end)
        keys = list(cache.keys())
        assert keys[-1] == 'z'
        assert keys[0] in ('y', 'x')
    
    def test_multiple_accesses_maintain_order(self):
        """Multiple accesses should maintain correct LRU order."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['d'] = 4
        
        # Access in order: d, c, b
        _ = cache['d']
        _ = cache['c']
        _ = cache['b']
        
        # Order should be a, d, c, b (a is LRU, b is MRU)
        keys = list(cache.keys())
        assert keys[-1] == 'b'
        assert keys[0] == 'a'
    
    def test_setitem_also_moves_to_end(self):
        """Setting an existing key should also move it to end."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        # Update 'a'
        cache['a'] = 10
        
        # 'a' should now be at the end
        keys = list(cache.keys())
        assert keys[-1] == 'a'


class TestEdgeCases:
    """Edge case tests."""
    
    def test_empty_cache_operations(self):
        """Operations on empty cache should behave correctly."""
        cache = make_cache(5)
        
        # Contains should be False
        assert 'any' not in cache
        assert cache.get('any') is None
        
        # Iteration should yield nothing
        keys = list(cache.keys())
        assert len(keys) == 0
        
        # Popitem should fail
        with pytest.raises(KeyError):
            cache.popitem()
    
    def test_many_items_exceeds_maxsize(self):
        """Many items should properly evict oldest."""
        cache = make_cache(10)
        
        # Insert 20 items
        for i in range(20):
            cache[f'k{i}'] = i
        
        # Should only have 10 items
        assert len(cache) == 10
        
        # Keys 10-19 should be present, 0-9 should be gone
        for i in range(10):
            assert f'k{i}' not in cache
        for i in range(10, 20):
            assert f'k{i}' in cache
    
    def test_popitem_removes_and_returns_correctly(self):
        """Popitem should remove and return the LRU item."""
        cache = make_cache(5)
        cache['first'] = 1
        cache['second'] = 2
        cache['third'] = 3
        
        key, value = cache.popitem()
        assert key == 'first'
        assert value == 1
        assert len(cache) == 2
        assert 'first' not in cache


class TestGetSetDelConsistency:
    """Tests for consistency between get, set, and del operations."""
    
    def test_delitem_removes_from_both(self):
        """Delete should remove from both underlying structures."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        
        del cache['a']
        
        assert 'a' not in cache
        assert 'b' in cache
        assert len(cache) == 1
    
    def test_setitem_overwrites_and_updates_order(self):
        """Set on existing key should overwrite and update order."""
        cache = make_cache(5)
        cache['a'] = 1
        cache['b'] = 2
        
        cache['a'] = 100
        
        assert cache['a'] == 100
        # 'a' should be at the end
        keys = list(cache.keys())
        assert keys[-1] == 'a'
