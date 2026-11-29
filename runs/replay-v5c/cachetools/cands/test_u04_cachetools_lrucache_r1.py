from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache
from hypothesis import given, strategies as st


class ReferenceLRUCache:
    """Reference implementation of LRU cache using OrderedDict."""
    
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = {}
        self._order = []
    
    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        value = self._data[key]
        # Move to end (most recently used)
        self._order.remove(key)
        self._order.append(key)
        return value
    
    def __setitem__(self, key, value):
        if key in self._data:
            del self._data[key]
            self._order.remove(key)
        else:
            if len(self._data) >= self.maxsize:
                # Remove least recently used (first in order)
                lru_key = self._order.pop(0)
                del self._data[lru_key]
        self._data[key] = value
        self._order.append(key)
    
    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        self._order.remove(key)
    
    def popitem(self):
        if not self._data:
            raise KeyError("LRUCache is empty")
        lru_key = self._order.pop(0)
        return lru_key, self._data.pop(lru_key)
    
    def __contains__(self, key):
        return key in self._data
    
    def __iter__(self):
        return iter(self._data)
    
    def __len__(self):
        return len(self._data)


@pytest.fixture(params=[1, 2, 3, 5])
def small_maxsize(request):
    return request.param


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_init_and_empty(maxsize):
    cache = LRUCache(maxsize)
    assert len(cache) == 0
    assert cache.maxsize == maxsize
    assert 'a' not in cache


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=10))
def test_basic_set_get_with_lru_order(cache_inputs):
    """Test basic set/get and LRU ordering with reference."""
    ref_cache = ReferenceLRUCache(maxsize=3)
    test_cache = LRUCache(maxsize=3)
    
    for item in cache_inputs:
        ref_cache[item] = item * 2
        test_cache[item] = item * 2
    
    for key in list(ref_cache.keys()):
        assert ref_cache[key] == test_cache[key], f"Value mismatch at key {key}"
        assert key in test_cache, f"Key {key} missing from test cache"
    
    # Check LRU eviction - the first inserted should be evicted when full
    if len(cache_inputs) >= 3:
        # Access items to make them MRU
        for key in list(test_cache.keys()):
            _ = test_cache[key]
        
        # Insert new items that will cause eviction
        test_cache[cache_inputs[-1]] = cache_inputs[-1] * 2
        test_cache[cache_inputs[-2]] = cache_inputs[-2] * 2
        
        # The oldest item should now be gone
        if len(cache_inputs) >= 3:
            assert cache_inputs[0] not in test_cache, "Oldest item should have been evicted"


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_getitem_updates_recency_at_boundary(maxsize):
    """Test that getitem updates recency even when key was just accessed."""
    cache = LRUCache(maxsize=maxsize)
    
    # Insert items
    for i in range(maxsize + 1):
        cache[i] = i
    
    # At this point, item 0 should be LRU (evicted next)
    # But accessing it should make it MRU
    _ = cache[0]  # Access the LRU item
    
    # Now insert a new item - 0 should NOT be evicted because we just accessed it
    cache[maxsize] = maxsize
    
    assert 0 in cache, "Item 0 should still be in cache after being accessed"
    assert maxsize in cache, f"New item {maxsize} should be in cache"


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_contains_agrees_with_getitem_at_boundary(maxsize):
    """Test that 'in' operator agrees with getitem at boundary conditions."""
    cache = LRUCache(maxsize=maxsize)
    
    # Test with existing keys
    for i in range(maxsize + 1):
        cache[i] = i
        assert (i in cache) == True, f"Key {i} should be in cache"
    
    # Test with non-existing keys
    for i in range(maxsize + 10):
        if i not in cache:
            try:
                _ = cache[i]
                in_result = True
            except KeyError:
                in_result = False
            assert (i in cache) == in_result, f"Mismatch for key {i}: in={i in cache}, got={in_result}"


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_popitem_returns_lru_pair(maxsize):
    """Test that popitem returns the least recently used item."""
    cache = LRUCache(maxsize=maxsize)
    
    # Insert items in order
    for i in range(maxsize + 2):
        cache[i] = i * 10
    
    # Pop items multiple times and check they come out in LRU order
    popped_keys = []
    for _ in range(len(cache)):
        key, value = cache.popitem()
        popped_keys.append(key)
    
    # Should be in increasing order (LRU to MRU)
    assert popped_keys == sorted(popped_keys), f"Items should be popped in LRU order, got {popped_keys}"


@given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=8))
def test_popitem_consistency_with_reference(pop_items):
    """Differential test: compare popitem behavior with reference implementation."""
    ref_cache = ReferenceLRUCache(maxsize=5)
    test_cache = LRUCache(maxsize=5)
    
    # Build both caches identically
    for item in pop_items:
        ref_cache[item] = item * 2
        test_cache[item] = item * 2
    
    # Pop from both and compare
    for _ in range(len(ref_cache)):
        ref_key, ref_val = ref_cache.popitem()
        test_key, test_val = test_cache.popitem()
        
        assert ref_key == test_key, f"Popitem returned different keys: ref={ref_key}, test={test_key}"
        assert ref_val == test_val, f"Popitem returned different values: ref={ref_val}, test={test_val}"


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_delete_and_update_at_boundary(maxsize):
    """Test that delete followed by update works correctly at capacity boundary."""
    cache = LRUCache(maxsize=maxsize)
    
    # Fill cache
    for i in range(maxsize):
        cache[i] = i
    
    # Delete middle item
    mid = maxsize // 2
    del cache[mid]
    assert mid not in cache
    
    # Update an existing item (should move to MRU)
    cache[0] = 999
    assert cache[0] == 999
    
    # Insert new item - should evict LRU which is now 1 (since 0 moved to MRU)
    cache[maxsize] = maxsize * 2
    
    # Check what was evicted
    assert 1 not in cache, f"Item 1 should have been evicted (it was LRU after deleting {mid})"
    assert maxsize in cache, f"New item {maxsize} should be in cache"


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_update_moves_to_end(maxsize):
    """Test that updating an existing key moves it to MRU position."""
    cache = LRUCache(maxsize=maxsize)
    
    # Insert items
    for i in range(maxsize):
        cache[i] = i
    
    # Update middle item
    mid = maxsize // 2
    cache[mid] = mid * 100
    
    # Insert new item - should evict LRU which is 0
    cache[maxsize] = maxsize * 2
    
    # 0 should be evicted, but mid should NOT be (we just updated it)
    assert 0 not in cache, "Item 0 should have been evicted"
    assert mid in cache, f"Updated item {mid} should still be in cache"
    assert cache[mid] == mid * 100, f"Updated value should be preserved"


@pytest.mark.parametrize("maxsize", [1, 2, 3, 5])
def test_popitem_on_empty_raises_correctly(maxsize):
    """Test that popitem on empty cache raises KeyError."""
    cache = LRUCache(maxsize=maxsize)
    
    with pytest.raises(KeyError) as exc_info:
        cache.popitem()
    
    # Check that it's a KeyError (not some other exception)
    assert isinstance(exc_info.value, KeyError)
    
    # Note: We don't assert exact message content as per test hygiene guidelines


def test_empty_cache_iteration():
    """Test iteration over empty cache."""
    cache = LRUCache(maxsize=5)
    assert list(cache) == []
    assert len(list(cache)) == 0


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_cross_method_consistency_random_ops(random_ops):
    """Metamorphic test: random sequence of operations should be consistent."""
    ref_cache = ReferenceLRUCache(maxsize=3)
    test_cache = LRUCache(maxsize=3)
    
    for op in random_ops:
        key = op['key']
        val = op.get('value')
        op_type = op['type']
        
        if op_type == 'set':
            ref_cache[key] = val
            test_cache[key] = val
        elif op_type == 'get':
            if key in ref_cache:
                _ = ref_cache[key]
                _ = test_cache[key]
            else:
                try:
                    _ = ref_cache[key]
                except KeyError:
                    pass
                try:
                    _ = test_cache[key]
                except KeyError:
                    pass
        elif op_type == 'delete':
            if key in ref_cache:
                del ref_cache[key]
                del test_cache[key]
            else:
                try:
                    del ref_cache[key]
                except KeyError:
                    pass
                try:
                    del test_cache[key]
                except KeyError:
                    pass
        elif op_type == 'popitem':
            if ref_cache:
                ref_key, ref_val = ref_cache.popitem()
                test_key, test_val = test_cache.popitem()
                assert ref_key == test_key, f"Popitem key mismatch: {ref_key} vs {test_key}"
                assert ref_val == test_val, f"Popitem value mismatch: {ref_val} vs {test_val}"
        elif op_type == 'check':
            # Just check consistency without modifying state
            for k in list(ref_cache.keys()):
                assert k in test_cache, f"Key {k} missing from test cache"
                assert ref_cache[k] == test_cache[k], f"Value mismatch at {k}"


def test_update_default_argument_behavior():
    """Test that calling with default arguments behaves same as explicit defaults."""
    cache1 = LRUCache(maxsize=5)
    cache2 = LRUCache(maxsize=5, getsizeof=None)
    
    # Both should behave identically
    for i in range(6):
        cache1[i] = i * 10
        cache2[i] = i * 10
    
    assert len(cache1) == len(cache2) == 5
    assert list(cache1.keys()) == list(cache2.keys())
    for k in cache1:
        assert cache1[k] == cache2[k]
