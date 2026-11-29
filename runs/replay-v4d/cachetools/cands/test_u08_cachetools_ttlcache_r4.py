"""Tests for TTLCache focusing on boundary conditions and operator correctness."""
from cachetools import *  # noqa: F401,F403

import math
from cachetools import TTLCache


class FixedTimer:
    """A timer that returns a fixed value."""
    def __init__(self, start=0):
        self.start = start

    def __call__(self):
        return self.start

    def __enter__(self):
        return self.start

    def __exit__(self, *args):
        pass


def test_contains_exact_expiry_boundary():
    """Test that items are considered present exactly at their expiry time (<=)."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['key'] = 'value'
    
    # At t=0, item expires at 5, so it should be present
    assert 'key' in cache
    
    # At t=5, item expires at 5, should still be present (inclusive boundary)
    cache.timer.start = 5
    assert 'key' in cache
    
    # At t=6, item expired, should not be present
    cache.timer.start = 6
    assert 'key' not in cache


def test_getitem_exact_expiry_boundary():
    """Test that getitem works correctly at the exact expiry boundary."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['key'] = 'value'
    
    # Access at t=5 should work (not expired yet)
    cache.timer.start = 5
    assert cache['key'] == 'value'
    
    # Access at t=6 should raise KeyError (expired)
    cache.timer.start = 6
    try:
        cache['key']
        assert False, "Should have raised KeyError"
    except KeyError:
        pass


def test_iter_at_exact_expiry_boundary():
    """Test iteration includes items exactly at their expiry time."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['a'] = 'a_val'
    cache['b'] = 'b_val'
    
    # At t=5, both items should be iterated (expires at 5 is inclusive)
    cache.timer.start = 5
    keys = list(cache)
    assert set(keys) == {'a', 'b'}
    
    # At t=6, only b should remain
    cache.timer.start = 6
    keys = list(cache)
    assert set(keys) == {'b'}


def test_delitem_on_expired_item():
    """Test that delitem raises KeyError when trying to delete an expired item."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['key'] = 'value'
    
    # Item is valid at t=5
    cache.timer.start = 5
    assert 'key' in cache
    
    # Try to delete at t=6 (expired) - should raise KeyError
    cache.timer.start = 6
    try:
        del cache['key']
        assert False, "Should have raised KeyError"
    except KeyError:
        pass


def test_setdefault_respects_ttl_boundary():
    """Test that setdefault respects TTL boundary correctly."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    
    # Set default at t=0
    result = cache.setdefault('key', 'default')
    assert result == 'default'
    assert 'key' in cache
    
    # Check at exact expiry t=5
    cache.timer.start = 5
    assert 'key' in cache
    assert cache.get('key') == 'default'
    
    # After expiry t=6
    cache.timer.start = 6
    assert 'key' not in cache
    result = cache.setdefault('key', 'new_default')
    assert result == 'new_default'


def test_expire_removes_exact_boundary_items():
    """Test that expire removes items that have exceeded their TTL."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['a'] = 'a'
    cache['b'] = 'b'
    cache['c'] = 'c'
    
    # At t=5, all items are still valid (expires at 5 is inclusive)
    cache.timer.start = 5
    expired = list(cache.expire(5))
    assert len(expired) == 0
    
    # At t=6, all items should be expired
    cache.timer.start = 6
    expired = list(cache.expire(6))
    assert len(expired) == 3


def test_maxsize_with_ttl_interaction():
    """Test interaction between maxsize and TTL eviction."""
    cache = TTLCache(maxsize=2, ttl=10, timer=FixedTimer(0))
    
    # Fill cache
    cache['a'] = 'a'
    cache['b'] = 'b'
    assert len(cache) == 2
    
    # Add third item with same TTL, should evict LRU (a)
    cache['c'] = 'c'
    assert len(cache) == 2
    assert 'a' not in cache
    assert 'b' in cache
    assert 'c' in cache
    
    # Now test TTL expiration
    cache.timer.start = 100
    expired = list(cache.expire(100))
    assert len(expired) == 2


def test_cross_method_consistency_at_expiry():
    """Ensure all access methods agree at the exact expiry boundary."""
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['key'] = 'value'
    
    # At exact expiry t=5, all methods should see the item as valid
    cache.timer.start = 5
    
    # __contains__
    assert 'key' in cache
    
    # __getitem__
    assert cache['key'] == 'value'
    
    # __iter__
    assert 'key' in list(cache)
    
    # get method
    assert cache.get('key') == 'value'
    
    # setdefault
    assert cache.setdefault('key', 'default') == 'value'
    
    # pop
    val = cache.pop('key')
    assert val == 'value'
    assert len(cache) == 0


def test_differential_random_operations():
    """Differential test comparing TTLCache against a reference implementation."""
    import random
    
    class SimpleCache:
        """Reference simple cache without TTL for comparison of basic operations."""
        def __init__(self, maxsize):
            self.maxsize = maxsize
            self._data = {}
            self._order = []
        
        def __setitem__(self, key, value):
            if key in self._data:
                self._order.remove(key)
            self._data[key] = value
            self._order.append(key)
            while len(self._data) > self.maxsize:
                oldest = self._order.pop(0)
                del self._data[oldest]
        
        def __getitem__(self, key):
            self._order.remove(key)
            self._order.append(key)
            return self._data[key]
        
        def __delitem__(self, key):
            del self._data[key]
            self._order.remove(key)
        
        def __contains__(self, key):
            return key in self._data
        
        def __iter__(self):
            return iter(self._data)
        
        def __len__(self):
            return len(self._data)
        
        def clear(self):
            self._data.clear()
            self._order.clear()
    
    random.seed(42)
    
    for i in range(100):
        maxsize = random.choice([1, 2, 5, 10])
        ttl = random.randint(1, 10)
        
        ref_cache = SimpleCache(maxsize)
        test_cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=FixedTimer(0))
        
        # Random operations
        for j in range(random.randint(5, 20)):
            op = random.choice(['set', 'get', 'delete', 'clear'])
            key = f"key_{random.randint(0, 100)}"
            
            if op == 'set':
                val = f"val_{j}"
                ref_cache[key] = val
                test_cache[key] = val
            
            elif op == 'get':
                if key in ref_cache:
                    ref_cache[key]  # Access to update order
                    test_cache[key]  # This might expire, but we're just testing consistency
            
            elif op == 'delete':
                if key in ref_cache:
                    del ref_cache[key]
                    try:
                        del test_cache[key]
                    except KeyError:
                        pass  # Test cache might have different state due to TTL
            
            elif op == 'clear':
                ref_cache.clear()
                test_cache.clear()
        
        # Compare states
        ref_keys = set(ref_cache.keys())
        test_keys = set(test_cache.keys())
        
        # Keys should match (ignoring TTL effects which are expected)
        assert ref_keys == test_keys, f"Mismatch after {i} iterations: {ref_keys} vs {test_keys}"


def test_many_items_with_varying_ttls():
    """Test behavior with many items and varying TTLs."""
    class IncrementalTimer:
        def __init__(self, start=0):
            self.time = start
        
        def __call__(self):
            return self.time
        
        def __enter__(self):
            return self.time
        
        def __exit__(self, *args):
            pass
    
    timer = IncrementalTimer(0)
    cache = TTLCache(maxsize=100, ttl=1, timer=timer)
    
    # Insert many items
    for i in range(100):
        cache[f'item_{i}'] = i
    
    # At t=1, all items should still be valid (TTL is 1, expires at 1 is inclusive)
    timer.time = 1
    assert len(cache) == 100
    
    # At t=2, all items should be expired
    timer.time = 2
    assert len(cache) == 0


def test_pickle_and_restore_ttl():
    """Test that pickling preserves TTL and expiration times."""
    import copy
    
    class FixedTimer:
        def __init__(self, val):
            self.val = val
        
        def __call__(self):
            return self.val
        
        def __enter__(self):
            return self.val
        
        def __exit__(self, *args):
            pass
    
    cache = TTLCache(maxsize=10, ttl=5, timer=FixedTimer(0))
    cache['key'] = 'value'
    
    # Pickle and restore
    import pickle
    pickled = pickle.dumps(cache)
    restored = pickle.loads(pickled)
    
    # TTL should be preserved
    assert restored.ttl == cache.ttl
    
    # State should be consistent
    assert 'key' in restored
    assert restored['key'] == 'value'
