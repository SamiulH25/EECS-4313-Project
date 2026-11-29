"""Tests for cachetools._TimedCache focusing on timer context manager and boundary behavior."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from datetime import timedelta

# Import the base class directly
from cachetools import _TimedCache


class FakeTimer:
    """A fake timer that tracks calls and returns predictable values."""
    
    def __init__(self):
        self.call_count = 0
        self.base_time = 0.0
    
    def __call__(self):
        self.call_count += 1
        return self.base_time + (self.call_count - 1) * 10.0
    
    def advance(self, delta):
        self.base_time += delta
    
    def reset(self):
        self.call_count = 0
        self.base_time = 0.0


class TestTimedCacheContextManager:
    """Test the timer context manager used throughout _TimedCache."""
    
    def test_context_manager_advances_timer_on_exit(self):
        """Timer should be advanced when exiting the context manager."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        with cache:
            pass
        
        assert timer.call_count >= 1
    
    def test_context_manager_with_actual_operations(self):
        """Operations inside context manager should use current timer value."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        with cache:
            # Timer is called during expire check
            assert timer.call_count > 0


class TestCurrsizeWithTimer:
    """Test currsize property uses timer correctly."""
    
    def test_currsize_updates_after_expiry(self):
        """currsize should reflect expired items."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        # Add items
        cache[1] = "a"
        cache[2] = "b"
        cache[3] = "c"
        
        initial_size = cache.currsize
        assert initial_size == 3
        
        # Advance time past expiration (items expire at insertion + 100ms)
        timer.advance(0.150)
        
        # currsize should be reduced after expiry
        new_size = cache.currsize
        assert new_size < initial_size


class TestClearWithTimer:
    """Test clear method uses timer context."""
    
    def test_clear_removes_all_items(self):
        """clear should remove all items from the cache."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "a"
        cache[2] = "b"
        cache[3] = "c"
        
        cache.clear()
        
        assert len(cache) == 0
        assert cache.currsize == 0
    
    def test_clear_resets_state(self):
        """After clear, cache should be empty."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "a"
        cache.clear()
        
        assert 1 not in cache
        assert cache.get(1) is None


class TestGetWithTimer:
    """Test get method uses timer context."""
    
    def test_get_with_expired_item_returns_default(self):
        """get on expired item should return default without raising."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "original"
        
        # Expire the item
        timer.advance(0.150)
        
        # Get should return default since item is expired
        result = cache.get(1, "default")
        assert result == "default"
    
    def test_get_with_valid_item_returns_value(self):
        """get on valid item should return the value."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "value"
        
        result = cache.get(1)
        assert result == "value"


class TestPopWithTimer:
    """Test pop method uses timer context."""
    
    def test_pop_expired_item_returns_default(self):
        """pop on expired item should return default."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "value"
        timer.advance(0.150)
        
        result = cache.pop(1, "default")
        assert result == "default"
    
    def test_pop_valid_item_returns_and_removes(self):
        """pop on valid item should return and remove it."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "value"
        
        result = cache.pop(1)
        assert result == "value"
        assert 1 not in cache


class TestSetdefaultWithTimer:
    """Test setdefault method uses timer context."""
    
    def test_setdefault_creates_if_missing(self):
        """setdefault should create item if missing."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache.setdefault(1, "new_value")
        
        assert cache[1] == "new_value"
    
    def test_setdefault_noop_if_exists(self):
        """setdefault should not change existing value."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "existing"
        cache.setdefault(1, "different")
        
        assert cache[1] == "existing"


class TestLenAgreesWithConversion:
    """Test len() agrees with list conversion."""
    
    def test_len_equals_list_length(self):
        """len(cache) should equal len(list(cache))."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        cache[1] = "a"
        cache[2] = "b"
        cache[3] = "c"
        
        assert len(cache) == len(list(cache))
        assert len(cache) == 3
    
    def test_len_after_expiry(self):
        """len() should reflect expired items count."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=10, timer=timer)
        
        for i in range(5):
            cache[i] = f"value_{i}"
        
        initial_len = len(cache)
        assert initial_len == 5
        
        timer.advance(0.150)
        
        final_len = len(cache)
        assert final_len <= initial_len


class TestMaxsizeBoundary:
    """Test behavior at maxsize boundary."""
    
    def test_maxsize_exact_fill(self):
        """Cache should accept exactly maxsize items."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=5, timer=timer)
        
        for i in range(5):
            cache[i] = f"value_{i}"
        
        assert len(cache) == 5
    
    def test_maxsize_exceeding_evicts(self):
        """Adding beyond maxsize should evict old items."""
        timer = FakeTimer()
        cache = _TimedCache(maxsize=3, timer=timer)
        
        for i in range(5):
            cache[i] = f"value_{i}"
        
        assert len(cache) == 3


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_random_sequence_len_consistency(data):
    """Random sequence of operations should maintain len consistency."""
    timer = FakeTimer()
    cache = _TimedCache(maxsize=10, timer=timer)
    
    expected_len = 0
    
    for val in data:
        key = abs(val) % 10  # Use positive keys
        if key in cache:
            continue  # Skip if already exists to keep logic simple
        cache[key] = val
        expected_len += 1
        assert len(cache) == expected_len


@given(st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=50))
def test_random_sequence_get_pop_consistency(data):
    """Random sequence of gets and pops should be consistent."""
    timer = FakeTimer()
    cache = _TimedCache(maxsize=10, timer=timer)
    
    # First populate
    for i in range(10):
        cache[i] = f"value_{i}"
    
    # Now do random operations
    for op in data:
        key = op % 10
        if key in cache:
            # Try get then pop
            try:
                _ = cache.get(key)
            except KeyError:
                pass
            popped = cache.pop(key, None)
            if popped is not None:
                assert key not in cache
        else:
            # Try to get non-existent
            assert cache.get(key, "not_found") == "not_found"