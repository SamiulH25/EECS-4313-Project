from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st

from cachetools import LRUCache


class RefLRU:
    """Reference LRU implementation that tracks access order."""
    def __init__(self, maxsize, getsizeof=None):
        self.maxsize = maxsize
        self.getsizeof = getsizeof or (lambda x: 1)
        self._data = {}
        self._order = []
        self._evictions = []

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        # Move accessed item to end (most recently used)
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            self._order.remove(key)
            self._order.append(key)
        else:
            while len(self._data) >= self.maxsize and self.maxsize > 0:
                oldest_key = self._order.pop(0)
                del self._data[oldest_key]
                self._evictions.append(oldest_key)
            self._data[key] = value
            self._order.append(key)

    def __delitem__(self, key):
        self._order.remove(key)
        del self._data[key]

    def popitem(self):
        try:
            key = self._order.pop(0)
            value = self._data.pop(key)
            return key, value
        except IndexError:
            raise KeyError("LRU is empty") from None

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def clear(self):
        self._data.clear()
        self._order.clear()
        self._evictions.clear()

    @property
    def evictions(self):
        return list(self._evictions)


def test_init_empty_cache():
    cache = LRUCache(maxsize=5)
    assert len(cache) == 0
    assert cache.maxsize == 5
    assert cache.currsize() == 0


def test_init_with_getsizeof():
    cache = LRUCache(maxsize=5, getsizeof=len)
    assert cache.maxsize == 5
    assert cache.currsize() == 0


def test_setitem_basic():
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    assert cache['a'] == 1
    assert len(cache) == 1


def test_setitem_updates_access_order():
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    # Access 'a' to make it most recently used
    cache['a']
    # Now 'b' should be least recently used
    cache['d'] = 4
    # Should evict 'b', not 'a'
    assert 'b' not in cache
    assert 'a' in cache
    assert len(cache) == 3


def test_setitem_exceeds_maxsize_evicts_lru():
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Should evict 'a'
    assert 'a' not in cache
    assert 'b' in cache
    assert 'c' in cache
    assert len(cache) == 2


def test_delitem_removes_from_order():
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    del cache['a']
    assert 'a' not in cache
    assert len(cache) == 2


def test_popitem_returns_lru():
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    key, value = cache.popitem()
    assert key == 'a'
    assert value == 1
    assert len(cache) == 2


def test_popitem_on_empty_raises():
    cache = LRUCache(maxsize=2)
    with pytest.raises(KeyError) as excinfo:
        cache.popitem()
    assert "LRUCache is empty" in str(excinfo.value)


def test_update_moves_key_to_end():
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Evicts 'a'
    # Now 'b' is LRU
    cache['a'] = 10  # Updates 'a' at end, should evict 'b'
    assert 'b' not in cache
    assert 'a' in cache
    assert cache['a'] == 10


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=10))
def test_random_operations_reflects_lru_behavior(values):
    ref = RefLRU(maxsize=3)
    cache = LRUCache(maxsize=3)
    
    for v in values:
        key = f"k{v}"
        cache[key] = v * 2
        
        if key not in cache:
            continue
            
        # Verify both caches agree on presence
        assert (key in cache) == (key in ref)
        
        # Verify both caches agree on value if present
        if key in cache:
            assert cache[key] == ref[key]
            
        # Verify lengths match
        assert len(cache) == len(ref)


@given(st.lists(st.text(), min_size=0, max_size=5))
def test_string_keys_lru_order(keys):
    ref = RefLRU(maxsize=2)
    cache = LRUCache(maxsize=2)
    
    for k in keys:
        cache[k] = k.upper()
        
        if k not in cache:
            continue
            
        assert (k in cache) == (k in ref)
        if k in cache:
            assert cache[k] == ref[k]
        assert len(cache) == len(ref)


def test_contains_after_access():
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    
    # Access 'a'
    val = cache['a']
    
    # Add new item - 'b' should be evicted (it's LRU after 'a' was accessed)
    cache['c'] = 3
    
    assert 'a' in cache
    assert 'b' not in cache
    assert 'c' in cache


def test_get_default_does_not_update_order():
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    
    # Get default for missing key - should NOT update order of existing items
    val = cache.get('c', 'default')
    assert val == 'default'
    
    # Add new item - 'a' should be evicted (not 'b' since 'b' was never accessed)
    cache['d'] = 4
    
    assert 'a' not in cache
    assert 'b' in cache
    assert 'd' in cache
    assert len(cache) == 2


def test_clear_resets_state():
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Evicts 'a'
    
    cache.clear()
    
    assert len(cache) == 0
    assert 'a' not in cache
    assert 'b' not in cache
    assert 'c' not in cache


def test_iteration_order_is_mru_first():
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache['a']  # Make 'a' MRO
    cache['d'] = 4  # Evicts 'b'
    
    # Iteration order should be MRO to LRO
    keys = list(cache.keys())
    assert keys[-1] == 'b'  # Last inserted/least recently used


def test_differential_with_reference_small_inputs():
    """Test that LRUCache behaves like reference implementation for small inputs."""
    test_cases = [
        ([], 2),
        ([1], 2),
        ([1, 2], 2),
        ([1, 2, 3], 2),
        ([1, 2, 3, 4], 2),
        ([1, 2, 3, 4, 5], 3),
        ([1, 2, 3, 4, 5, 6], 3),
    ]
    
    for ops, maxsize in test_cases:
        ref = RefLRU(maxsize=maxsize)
        cache = LRUCache(maxsize=maxsize)
        
        for op in ops:
            cache[op] = op * 10
            
            assert len(cache) == len(ref), f"Length mismatch after {op}"
            
            for k in cache:
                assert k in ref, f"Key {k} missing in ref"
                assert cache[k] == ref[k], f"Value mismatch for key {k}"