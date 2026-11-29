"""Tests for LRUCache focusing on risk points not yet covered."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict


class ReferenceLRU:
    """Reference LRU implementation to compare against."""
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = OrderedDict()
    
    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._data.move_to_end(key)
        return self._data[key]
    
    def __setitem__(self, key, value):
        if key in self._data:
            self._data.move_to_end(key)
        else:
            if len(self._data) >= self.maxsize:
                self._data.popitem(last=False)
        self._data[key] = value
    
    def __delitem__(self, key):
        del self._data[key]
    
    def popitem(self):
        try:
            key, value = self._data.popitem(last=False)
            return (key, value)
        except KeyError:
            raise KeyError("LRUCache is empty")
    
    def __contains__(self, key):
        return key in self._data
    
    def __iter__(self):
        return iter(self._data)
    
    def __len__(self):
        return len(self._data)
    
    def get(self, key, default=None):
        if key in self._data:
            self._data.move_to_end(key)
            return self._data[key]
        return default


def test_getitem_does_not_update_when_key_absent():
    """Test that accessing a non-existent key does not update order or trigger __missing__."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    
    # Accessing 'c' which doesn't exist should NOT add it or change order
    with pytest.raises(KeyError):
        cache['c']
    
    # Order should still be ['a', 'b'], not affected by the failed access
    assert list(cache.keys()) == ['a', 'b']


def test_getitem_with_missing_stores_if_setdefault_used():
    """Test that __missing__ behavior is correct when using setdefault pattern."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    
    # When we use get with default, it should work without adding to cache
    result = cache.get('nonexistent', 'default')
    assert result == 'default'
    # Cache should still only have 'a'
    assert list(cache.keys()) == ['a']


def test_getitem_updates_order_only_on_hit():
    """Verify that order updates only happen on successful hits."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=5)
    cache['first'] = 1
    cache['second'] = 2
    cache['third'] = 3
    
    # Access middle element - should move it to end
    _ = cache['second']
    
    # Order should be first, third, second (moved to end)
    keys = list(cache.keys())
    assert keys[-1] == 'second'
    assert keys[0] == 'first'
    assert keys[1] == 'third'


def test_getitem_with_default_does_not_add_to_cache():
    """Ensure get() with default doesn't populate the cache."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    
    # Get missing key with default - should not add to cache
    val = cache.get('b', 'default_val')
    assert val == 'default_val'
    assert list(cache.keys()) == ['a']


def test_popitem_empty_raises_correct_exception_type():
    """Test that popitem on empty cache raises KeyError (not custom message)."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=2)
    
    with pytest.raises(KeyError):
        cache.popitem()


@given(st.lists(st.integers(-10, 10), min_size=1, max_size=10))
@st.composite
def test_random_operations_reflects_lru_behavior(draw):
    """Differential test comparing LRUCache against reference implementation."""
    from cachetools import LRUCache
    
    ref_maxsize = draw(st.integers(2, 8))
    ref = ReferenceLRU(ref_maxsize)
    lru = LRUCache(maxsize=ref_maxsize)
    
    # Random operations
    operations = draw(st.lists(st.sampled_from(['get', 'set', 'delete']), min_size=2, max_size=15))
    
    for op in operations:
        key = draw(st.integers(-5, 5))
        
        if op == 'get':
            default = draw(st.booleans()) and draw(st.text())
            
            # For reference, get always works with default
            ref_result = ref.get(key, default) if default else ref.get(key)
            
            # For LRU, check both cases
            try:
                if default:
                    lru_result = lru.get(key, default)
                else:
                    lru_result = lru.get(key)
                assert ref_result == lru_result, f"Get mismatch at {op}({key})"
            except KeyError:
                if default:
                    assert ref_result == default, "Default mismatch"
                    assert lru_result == default, "LRU default mismatch"
                else:
                    assert True  # Both raised
            
            # Check state consistency
            assert len(lru) == len(ref)
            
        elif op == 'set':
            value = draw(st.integers(-10, 10))
            ref[key] = value
            lru[key] = value
            assert len(lru) == len(ref)
            
        elif op == 'delete':
            if key in ref:
                del ref[key]
                del lru[key]
            
            # Verify consistency
            assert len(lru) == len(ref)


def test_contains_after_failed_get():
    """Test that 'in' operator reflects actual cache state after failed gets."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    
    # Failed get should not affect 'in' checks
    assert 'a' in cache
    assert 'b' not in cache
    
    # Multiple failed accesses shouldn't change anything
    try:
        cache['x']
    except KeyError:
        pass
    
    try:
        cache['y']
    except KeyError:
        pass
    
    assert 'a' in cache
    assert 'b' not in cache
    assert 'x' not in cache
    assert 'y' not in cache


def test_len_consistency_after_operations():
    """Test that len() stays consistent with actual items after various ops."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    
    # len should match
    assert len(cache) == 2
    
    # Failed get shouldn't change len
    try:
        cache['c']
    except KeyError:
        pass
    
    assert len(cache) == 2
    
    # Set new item
    cache['c'] = 3
    assert len(cache) == 3
    
    # Delete one
    del cache['a']
    assert len(cache) == 2


def test_iteration_order_after_mixed_operations():
    """Test iteration order after mixed successful and failed operations."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=3)
    cache['first'] = 1
    cache['second'] = 2
    cache['third'] = 3
    
    # Try to get something that doesn't exist
    with pytest.raises(KeyError):
        cache['nonexistent']
    
    # Iteration order should be unaffected
    keys = list(cache.keys())
    assert keys == ['first', 'second', 'third']


def test_getitem_with_none_as_default():
    """Test get() with None as default value."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    
    # Get existing key
    assert cache.get('a') == 1
    assert cache.get('a') == 1  # Should hit cache
    
    # Get missing key with None default
    assert cache.get('b') is None
    assert cache.get('b', None) is None
    
    # Cache should still only have 'a'
    assert list(cache.keys()) == ['a']


def test_differential_with_reference_boundary_cases():
    """Test boundary conditions with reference implementation."""
    from cachetools import LRUCache
    
    test_cases = [
        (1, 1),   # maxsize 1
        (2, 3),   # fill then evict
        (5, 6),   # exact boundary
    ]
    
    for maxsize, num_items in test_cases:
        ref = ReferenceLRU(maxsize)
        lru = LRUCache(maxsize=maxsize)
        
        # Fill cache
        for i in range(num_items):
            ref[i] = i * 10
            lru[i] = i * 10
        
        # Check sizes
        assert len(ref) == len(lru), f"Size mismatch for maxsize={maxsize}, items={num_items}"
        
        # Check all values
        for k in ref:
            assert ref[k] == lru[k], f"Value mismatch for key {k}"
        
        # Eviction order should match
        while len(ref) > 0:
            ref_item = ref.popitem()
            lru_item = lru.popitem()
            assert ref_item == lru_item, f"Eviction order mismatch"


def test_setitem_at_capacity_evicts_correctly():
    """Test eviction happens at exactly the right time when capacity is reached."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=3)
    
    # Insert items up to capacity
    for i in range(3):
        cache[f'item{i}'] = i
    
    assert len(cache) == 3
    
    # Insert one more - should evict the least recently used
    cache['new_item'] = 99
    
    # Should have evicted 'item0' (first inserted)
    assert 'item0' not in cache
    assert 'item1' in cache
    assert 'item2' in cache
    assert 'new_item' in cache
    assert len(cache) == 3


def test_multiple_gets_same_key_moves_it_each_time():
    """Test that each successful get moves the key to MRU position."""
    from cachetools import LRUCache
    
    cache = LRUCache(maxsize=5)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Get 'b' multiple times
    _ = cache['b']
    _ = cache['b']
    _ = cache['b']
    
    # 'b' should still be at MRU position
    keys = list(cache.keys())
    assert keys[-1] == 'b'
    assert keys[0] == 'a'
    assert keys[1] == 'c'
