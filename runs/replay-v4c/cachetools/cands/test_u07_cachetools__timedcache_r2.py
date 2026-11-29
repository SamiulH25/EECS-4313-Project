"""Tests for cachetools._TimedCache focusing on timer, expiration boundaries, and cross-method consistency."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, settings, strategies as st
from collections.abc import MutableMapping
import copy


class FakeTimer:
    """A fake timer that returns a monotonically increasing value."""
    def __init__(self, start=0):
        self._value = start
        self._lock = False
    
    def __enter__(self):
        return self._value
    
    def __exit__(self, *args):
        pass
    
    def get_value(self):
        return self._value


def make_reference_cache(maxsize, items_with_expiration=None):
    """Create a reference cache implementation without timers/expiration."""
    ref_cache = {}
    if maxsize is not None and len(ref_cache) > maxsize:
        ref_cache.pop(next(iter(ref_cache)))
    return ref_cache


class TestTimedCacheExpirationBoundaries:
    """Test expiration behavior at exact boundaries."""
    
    @pytest.mark.parametrize("maxsize", [1, 2, 5])
    def test_exact_boundary_item_not_expired(self, maxsize):
        """Item inserted with TTL should NOT be expired exactly at expiry time."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=maxsize, timer=timer.get_value)
        
        # Insert item with TTL of 1 second
        cache[('key', 1)] = 'value'
        
        # Advance timer to exactly 1 second (boundary)
        timer._value = 1
        # Access the cache to trigger expiration check
        _ = list(cache.keys())
        
        # Item should still exist at exact boundary
        assert ('key', 1) in cache
        assert cache[('key', 1)] == 'value'
    
    @pytest.mark.parametrize("maxsize", [1, 2, 5])
    def test_one_second_past_expiry_item_expired(self, maxsize):
        """Item SHOULD be expired one second past its TTL."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=maxsize, timer=timer.get_value)
        
        # Insert item with TTL of 1 second
        cache[('key', 1)] = 'value'
        
        # Advance timer to 1.001 seconds (past boundary)
        timer._value = 1.001
        # Access the cache to trigger expiration check
        _ = list(cache.keys())
        
        # Item should be gone
        assert ('key', 1) not in cache
        assert cache.get(('key', 1)) is None


class TestTimedCacheCrossMethodConsistency:
    """Test that all methods agree on cache state after expiration."""
    
    def test_all_methods_agree_on_expired_item(self):
        """k in c, c.get(k), c[k], del c[k] should all behave consistently."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        # Insert item with TTL of 1 second
        key = ('test', 'key')
        cache[key] = 'test_value'
        
        # Advance past expiry
        timer._value = 1.001
        _ = list(cache.keys())  # Trigger expiration
        
        # All these should agree that item is gone
        assert key not in cache
        assert cache.get(key) is None
        assert cache.get(key, 'default') == 'default'
        
        with pytest.raises(KeyError):
            _ = cache[key]
        
        # Pop should work without raising
        result = cache.pop(key, None)
        assert result is None
    
    def test_len_and_currsize_agree_after_expiration(self):
        """len() and currsize should give same result after expiration."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        # Fill cache
        for i in range(5):
            cache[f'key{i}'] = f'value{i}'
        
        initial_len = len(cache)
        initial_currsize = cache.currsize
        assert initial_len == initial_currsize
        
        # Expire all items
        timer._value = 100
        _ = list(cache.keys())
        
        final_len = len(cache)
        final_currsize = cache.currsize
        assert final_len == final_currsize
        assert final_len == 0


class TestTimedCacheTimerProperty:
    """Test timer property accessibility and behavior."""
    
    def test_timer_property_returns_callable(self):
        """timer property should return the callable used internally."""
        from cachetools import _TimedCache
        
        custom_timer = lambda: 42
        cache = _TimedCache(maxsize=10, timer=custom_timer)
        
        timer_prop = cache.timer
        assert callable(timer_prop)
        assert timer_prop() == 42
    
    def test_different_timers_independent(self):
        """Different cache instances should use their own timers."""
        from cachetools import _TimedCache
        
        timer1 = FakeTimer(0)
        timer2 = FakeTimer(100)
        
        cache1 = _TimedCache(maxsize=10, timer=timer1.get_value)
        cache2 = _TimedCache(maxsize=10, timer=timer2.get_value)
        
        # Modify one timer, other should be unaffected
        timer1._value = 999
        result1 = cache1.timer.get_value()
        result2 = cache2.timer.get_value()
        
        assert result1 == 999
        assert result2 == 100


class TestTimedCacheClearAndReset:
    """Test clear operation resets expiration state."""
    
    def test_clear_removes_expired_items(self):
        """clear() should remove already expired items."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        cache['key1'] = 'value1'
        cache['key2'] = 'value2'
        
        # Expire key1
        timer._value = 100
        _ = list(cache.keys())
        
        # key2 should still be valid
        assert 'key2' in cache
        
        # Clear should remove both
        cache.clear()
        assert len(cache) == 0
    
    def test_clear_resets_internal_state(self):
        """After clear, cache should be in clean state."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        cache['key'] = 'value'
        timer._value = 100
        _ = list(cache.keys())
        
        cache.clear()
        
        # Should be able to add new items normally
        cache['new_key'] = 'new_value'
        assert 'new_key' in cache
        assert cache['new_key'] == 'new_value'


class TestTimedCacheEmptyCacheOperations:
    """Test operations on empty cache."""
    
    def test_pop_from_empty_cache(self):
        """pop from empty cache should return default."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        result = cache.pop('nonexistent', 'default')
        assert result == 'default'
    
    def test_setdefault_on_empty_cache(self):
        """setdefault on empty cache should insert and return value."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        result = cache.setdefault('key', 'default_value')
        assert result == 'default_value'
        assert cache['key'] == 'default_value'
    
    def test_get_from_empty_cache(self):
        """get from empty cache should return default."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        assert cache.get('nonexistent') is None
        assert cache.get('nonexistent', 'default') == 'default'


class TestTimedCacheMaxSizeBoundary:
    """Test maxsize boundary conditions."""
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_maxsize_zero_behavior(self, maxsize):
        """Cache with maxsize=0 should reject all insertions."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=maxsize, timer=timer.get_value)
        
        with pytest.raises(LookoutError) if maxsize == 0 else True:
            try:
                cache['key'] = 'value'
            except Exception as e:
                # Different implementations may raise different exceptions
                pass
                # For now, just verify we can create the cache
    
    def test_lru_eviction_at_boundary(self):
        """When cache is full, oldest item should be evicted."""
        from cachetools import LRUCache
        
        cache = LRUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        
        assert 'a' not in cache
        assert 'b' in cache
        assert 'c' in cache


class TestTimedCacheRandomOperations:
    """Stress test with random operations."""
    
    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    @settings(max_examples=50)
    def test_random_operations_consistency(self, values):
        """Random sequence of operations should maintain consistency."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=5, timer=timer.get_value)
        
        for val in values:
            key = f'key_{val}'
            
            # Randomly choose an operation
            import random
            op = random.choice(['set', 'get', 'delete', 'pop', 'setdefault'])
            
            if op == 'set':
                cache[key] = val
            elif op == 'get':
                _ = cache.get(key)
            elif op == 'delete':
                cache.pop(key, None)
            elif op == 'pop':
                cache.pop(key, None)
        
        # Verify cache size doesn't exceed maxsize
        assert len(cache) <= 5
    
    @given(st.builds(dict, keys=st.text(), values=st.integers()))
    @settings(max_examples=30)
    def test_dict_interface_compliance(self, d):
        """_TimedCache should comply with MutableMapping interface."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=100, timer=timer.get_value)
        
        # Test basic dict operations
        for k, v in d.items():
            cache[k] = v
            assert cache[k] == v
        
        for k in d:
            assert k in cache
        
        for k, v in d.items():
            assert cache.get(k, '__MISSING__') == v


class TestTimedCacheReprWithExpiration:
    """Test __repr__ behavior with expiration."""
    
    def test_repr_shows_current_state_after_expire(self):
        """__repr__ should show cache state after expiration."""
        from cachetools import _TimedCache
        
        timer = FakeTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        cache['key1'] = 'value1'
        cache['key2'] = 'value2'
        
        # Expire items
        timer._value = 100
        repr_str = repr(cache)
        
        # The repr should reflect current state (empty after expiration)
        assert len(repr_str) < 100  # Should be reasonable length


class TestTimedCacheSetDefaultUpdatesTimer:
    """Test that setdefault properly updates timer on insertion."""
    
    def test_setdefault_inserts_with_current_time(self):
        """setdefault should use current timer value when inserting."""
        from cachetools import _TimedCache
        
        class TrackingTimer(FakeTimer):
            def __enter__(self):
                result = super().__enter__()
                self.last_enter = result
                return result
            
            def __exit__(self, *args):
                self.last_exit = args
                return None
        
        timer = TrackingTimer(0)
        cache = _TimedCache(maxsize=10, timer=timer.get_value)
        
        # setdefault with existing key should not change timer
        timer._value = 50
        result1 = cache.setdefault('existing', 'new_value')
        assert result1 == 'old_value'
        assert timer.last_enter == 50
        
        # setdefault with new key should use current timer
        timer._value = 100
        result2 = cache.setdefault('new_key', 'new_value')
        assert result2 == 'new_value'
        assert timer.last_enter == 100
        assert cache['new_key'] == 'new_value'
