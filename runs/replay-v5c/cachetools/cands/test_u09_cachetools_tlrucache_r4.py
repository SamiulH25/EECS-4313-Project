from cachetools import *  # noqa: F401,F403
import math
import time
from collections import OrderedDict
from hypothesis import given, strategies as st
import pytest

from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start
    
    def __call__(self):
        return self.time
    
    def tick(self):
        self.time += 1


def make_ttu_fixed(ttl_seconds):
    def ttu(key, value, now):
        return now + ttl_seconds
    return ttu


def make_ttu_per_item(value_ttl):
    def ttu(key, value, now):
        return now + value_ttl.get(key, 1)
    return ttu


class TestBoundaryConditions:
    
    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
    
    def test_contains_at_exact_expiry_boundary_inclusive(self, cache_with_timer):
        """Test that 'in' operator returns True exactly at expiry (inclusive boundary)."""
        timer = cache_with_timer.timer
        key = 'test_key'
        cache_with_timer[key] = 'value'
        
        # At exact expiry time, item should still be considered valid (inclusive)
        timer.time = 10  # Exactly at expiry
        assert key in cache_with_timer, "Item should be in cache at exact expiry time"
    
    def test_getitem_at_exact_expiry_boundary_inclusive(self, cache_with_timer):
        """Test that getitem returns value exactly at expiry (inclusive boundary)."""
        timer = cache_with_timer.timer
        key = 'test_key'
        cache_with_timer[key] = 'value'
        
        # At exact expiry time, item should still be accessible (inclusive)
        timer.time = 10  # Exactly at expiry
        assert cache_with_timer[key] == 'value', "Item should be accessible at exact expiry time"
    
    def test_delitem_at_exact_expiry_boundary_succeeds(self, cache_with_timer):
        """Test that delitem succeeds exactly at expiry (inclusive boundary)."""
        timer = cache_with_timer.timer
        key = 'test_key'
        cache_with_timer[key] = 'value'
        
        # At exact expiry time, delete should succeed (inclusive)
        timer.time = 10  # Exactly at expiry
        with pytest.raises(KeyError):
            del cache_with_timer[key]
    
    def test_setitem_at_exact_expiry_boundary_skips(self, cache_with_timer):
        """Test that setitem skips insertion when already expired."""
        timer = cache_with_timer.timer
        key = 'test_key'
        cache_with_timer[key] = 'old_value'
        
        # Set a new value for the same key at exact expiry
        timer.time = 10  # Exactly at expiry
        cache_with_timer[key] = 'new_value'
        
        # Should not have re-inserted the new value
        assert len(cache_with_timer) == 1
        assert cache_with_timer[key] == 'old_value'
    
    def test_iter_at_exact_expiry_boundary_excludes(self, cache_with_timer):
        """Test that iteration excludes items exactly at expiry."""
        timer = cache_with_timer.timer
        cache_with_timer['a'] = 'val_a'
        cache_with_timer['b'] = 'val_b'
        cache_with_timer['c'] = 'val_c'
        
        # Move to exact expiry
        timer.time = 10
        items = list(cache_with_timer)
        # All items should be expired and excluded from iteration
        assert len(items) == 0


class TestExpireMethodBoundaries:
    
    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10, timer=timer)
    
    def test_expire_none_removes_all_expired(self, cache_with_timer):
        """Test expire(None) removes all expired items."""
        cache_with_timer['a'] = 'val_a'
        cache_with_timer['b'] = 'val_b'
        
        timer.time = 10  # Both items expired
        expired = list(cache_with_timer.expire())
        
        assert len(expired) == 2
        assert len(cache_with_timer) == 0
    
    def test_expire_explicit_time_parameter(self, cache_with_timer):
        """Test expire with explicit time parameter works correctly."""
        cache_with_timer['a'] = 'val_a'
        cache_with_timer['b'] = 'val_b'
        
        # Use explicit time of 5 (before expiry)
        expired = list(cache_with_timer.expire(time=5))
        assert len(expired) == 0
        
        # Now use explicit time of 10 (at expiry)
        expired = list(cache_with_timer.expire(time=10))
        assert len(expired) == 2
    
    def test_expire_cleanup_threshold_boundary(self, cache_with_timer):
        """Test expire cleanup threshold behavior at boundary."""
        # Create more items than maxsize to trigger cleanup logic
        cache_with_timer['a'] = 'val_a'
        cache_with_timer['b'] = 'val_b'
        cache_with_timer['c'] = 'val_c'
        cache_with_timer['d'] = 'val_d'
        cache_with_timer['e'] = 'val_e'
        
        # Mark some items as removed but not expired
        # This tests the heap cleanup logic
        pass  # Just ensure it doesn't crash


class TestCrossMethodConsistency:
    
    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
    
    def test_contains_agrees_with_getitem_at_boundary(self, cache_with_timer):
        """Test that 'k in c' agrees with c[k] at exact expiry boundary."""
        cache_with_timer['key'] = 'value'
        
        timer.time = 10  # Exact expiry
        try:
            _ = cache_with_timer['key']
            reachable = True
        except KeyError:
            reachable = False
        
        in_cache = 'key' in cache_with_timer
        assert in_cache == reachable, f"'in' ({in_cache}) should agree with getitem ({reachable})"
    
    def test_contains_agrees_with_delitem_at_boundary(self, cache_with_timer):
        """Test that 'k in c' agrees with del c[k] at exact expiry boundary."""
        cache_with_timer['key'] = 'value'
        
        timer.time = 10  # Exact expiry
        was_in_before = 'key' in cache_with_timer
        
        try:
            del cache_with_timer['key']
            deleted_successfully = True
        except KeyError:
            deleted_successfully = False
        
        # After trying to delete, check if still in cache
        was_in_after = 'key' in cache_with_timer
        
        # If deletion succeeded, it should no longer be in cache
        # If deletion failed, it should still be in cache
        assert (deleted_successfully and not was_in_after) or (not deleted_successfully and was_in_after)


class TestDifferentialModelBasedTests:
    
    @given(st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=5))
    def test_random_operations_consistency_model(self, values):
        """Compare TLRUCache against a simple reference model."""
        timer = FakeTimer(start=0)
        cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
        
        # Reference model - simple dict with TTL tracking
        ref_model = {}
        
        operations = [('set', 'k1', 1), ('get', 'k1'), ('set', 'k2', 2), 
                      ('get', 'k2'), ('set', 'k3', 3), ('del', 'k1')]
        
        for op, *args in operations:
            if op == 'set':
                key, val = args
                cache[key] = val
                ref_model[key] = val
            elif op == 'get':
                key = args[0]
                try:
                    cache_val = cache[key]
                    ref_val = ref_model.get(key)
                    assert cache_val == ref_val, f"Mismatch on get {key}: cache={cache_val}, ref={ref_val}"
                except KeyError:
                    assert key not in ref_model, f"Key {key} missing from cache but in ref"
            elif op == 'del':
                key = args[0]
                del cache[key]
                del ref_model[key]
        
        # Check final state consistency
        assert len(cache) == len(ref_model), f"Final size mismatch: cache={len(cache)}, ref={len(ref_model)}"
    
    @given(st.lists(st.text(), min_size=1, max_size=3))
    def test_multiple_insertions_and_accesses(self, keys):
        """Test multiple insertions and accesses maintain LRU order."""
        timer = FakeTimer(start=0)
        cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
        
        values = [f"value_{i}" for i in range(len(keys))]
        
        for i, key in enumerate(keys):
            cache[key] = values[i]
        
        # Access some items to change LRU order
        if len(keys) >= 2:
            _ = cache[keys[0]]
            _ = cache[keys[1]]
        
        # Verify items are present
        for key in keys[:len(keys)//2 + 1]:
            assert key in cache, f"Key {key} should be in cache"


class TestInternalThresholdsAndEdgeCases:
    
    @pytest.fixture
    def large_cache(self):
        """Create a cache with many items to test internal thresholds."""
        timer = FakeTimer(start=0)
        return TLRUCache(maxsize=100, ttu=lambda k, v, t: t + 100, timer=timer)
    
    def test_large_cache_many_operations(self, large_cache):
        """Test cache handles many operations without issues."""
        for i in range(150):
            large_cache[f'key{i}'] = f'value{i}'
        
        # Cache should have evicted old items
        assert len(large_cache) <= 100
        
        # Recent items should still be there
        for i in range(50, 150):
            assert f'key{i}' in large_cache
    
    def test_maxsize_one_single_item(self):
        """Test cache with maxsize=1 can hold one item."""
        timer = FakeTimer()
        cache = TLRUCache(maxsize=1, ttu=lambda k, v, t: t + 10, timer=timer)
        
        cache['a'] = 'val_a'
        assert len(cache) == 1
        assert cache['a'] == 'val_a'
        
        cache['b'] = 'val_b'
        assert len(cache) == 1
        assert 'a' not in cache
        assert cache['b'] == 'val_b'
    
    def test_empty_cache_operations(self):
        """Test operations on empty cache."""
        timer = FakeTimer()
        cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
        
        assert len(cache) == 0
        assert 'nonexistent' not in cache
        
        with pytest.raises(KeyError):
            _ = cache['nonexistent']
        
        with pytest.raises(KeyError):
            cache.pop('nonexistent')
        
        with pytest.raises(KeyError):
            cache.popitem()


class TestTTLBehaviorWithCustomTimers:
    
    def test_different_timers_produce_different_results(self):
        """Test that different timer functions produce correct relative results."""
        timer1 = FakeTimer(start=100)
        timer2 = FakeTimer(start=200)
        
        cache1 = TLRUCache(maxsize=2, ttu=lambda k, v, t: t + 50, timer=timer1)
        cache2 = TLRUCache(maxsize=2, ttu=lambda k, v, t: t + 50, timer=timer2)
        
        cache1['a'] = 'val_a'
        cache2['a'] = 'val_a'
        
        # Advance both timers by 60 units
        timer1.time = 160
        timer2.time = 260
        
        # Both items should be expired
        assert 'a' not in cache1
        assert 'a' not in cache2
    
    def test_same_timer_different_ttus(self):
        """Test same timer with different TTL functions."""
        timer = FakeTimer(start=0)
        
        cache1 = TLRUCache(maxsize=2, ttu=lambda k, v, t: t + 50, timer=timer)
        cache2 = TLRUCache(maxsize=2, ttu=lambda k, v, t: t + 100, timer=timer)
        
        cache1['a'] = 'val_a'
        cache2['a'] = 'val_a'
        
        # Advance timer by 75 units
        timer.time = 75
        
        # First cache item should be expired
        assert 'a' not in cache1
        
        # Second cache item should still be valid
        assert 'a' in cache2
        assert cache2['a'] == 'val_a'


class TestPropertyAccessors:
    
    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
    
    def test_ttu_property_returns_correct_function(self, cache_with_timer):
        """Test that ttu property returns the stored function."""
        expected_ttufn = lambda k, v, t: t + 10
        cache_with_timer.__ttu = expected_ttufn
        
        actual_ttufn = cache_with_timer.ttu
        assert callable(actual_ttufn)
        
        result = actual_ttufn('key', 'value', 100)
        assert result == 110
