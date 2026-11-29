from cachetools import *  # noqa: F401,F403
import math
import time
from datetime import timedelta, datetime

import pytest
from hypothesis import given, strategies as st
from cachetools import TTLCache


class FakeTimer:
    def __init__(self, initial=0):
        self.time = initial

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

    def freeze(self, t):
        self.time = t


class TestTTLCacheBoundaryConditions:
    """Tests for boundary conditions and exact equality cases."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        return TTLCache(maxsize=5, ttl=10, timer=timer)

    def test_contains_exactly_at_expiry_boundary(self, cache_with_timer):
        """__contains__ should return True when current time equals expires (inclusive)."""
        key = "test"
        value = 42
        now = 100
        expires = now + 10  # ttl=10
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = now
            cache_with_timer[key] = value
            assert cache_with_timer[key] == value
            assert key in cache_with_timer
            assert now < cache_with_timer._TTLCache__links[key].expires

        # Advance to exactly the expiry time
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = expires  # Exactly at expiry
            assert key in cache_with_timer  # Should still be present (<= is inclusive)
            assert cache_with_timer[key] == value

    def test_contains_just_after_expiry(self, cache_with_timer):
        """__contains__ should return False when current time exceeds expires."""
        key = "test"
        now = 100
        expires = now + 10
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = now
            cache_with_timer[key] = 42

        # Advance just past expiry
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = expires + 1
            assert key not in cache_with_timer

    def test_getitem_exactly_at_expiry_boundary(self, cache_with_timer):
        """__getitem__ should succeed when current time equals expires (inclusive)."""
        key = "test"
        now = 100
        expires = now + 10
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = now
            cache_with_timer[key] = 42

        # At exactly expiry, item should still be accessible
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = expires
            assert cache_with_timer[key] == 42

    def test_getitem_just_after_expiry_raises_keyerror(self, cache_with_timer):
        """__getitem__ should raise KeyError when item has expired."""
        key = "test"
        now = 100
        expires = now + 10
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = now
            cache_with_timer[key] = 42

        # Just past expiry
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = expires + 1
            with pytest.raises(KeyError):
                _ = cache_with_timer[key]

    def test_expire_with_none_time_removes_expired(self, cache_with_timer):
        """expire(None) should use current timer value."""
        key1 = "key1"
        key2 = "key2"
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 100
            cache_with_timer[key1] = 1
            cache_with_timer[key2] = 2

        # Advance time past key1's expiry but before key2's
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 109  # key1 expires at 110, key2 at 120
            result = cache_with_timer.expire(None)
            assert len(result) == 1
            assert (key1, 1) in result
            assert key1 not in cache_with_timer
            assert key2 in cache_with_timer

    def test_expire_with_explicit_time(self, cache_with_timer):
        """expire(time) should use the provided time parameter."""
        key1 = "key1"
        key2 = "key2"
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 100
            cache_with_timer[key1] = 1
            cache_with_timer[key2] = 2

        # Use explicit time that expires key1 but not key2
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 105  # key1 expires at 110, key2 at 120
            result = cache_with_timer.expire(105)
            assert len(result) == 1
            assert (key1, 1) in result
            assert key1 not in cache_with_timer
            assert key2 in cache_with_timer

    def test_iterator_includes_items_not_expired(self, cache_with_timer):
        """__iter__ should yield all non-expired keys."""
        key1 = "key1"
        key2 = "key2"
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 100
            cache_with_timer[key1] = 1
            cache_with_timer[key2] = 2

        # Both items should be in iterator
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 105
            keys = list(cache_with_timer)
            assert sorted(keys) == [key1, key2]

    def test_iterator_excludes_expired_items(self, cache_with_timer):
        """__iter__ should not yield expired items."""
        key1 = "key1"
        key2 = "key2"
        
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 100
            cache_with_timer[key1] = 1
            cache_with_timer[key2] = 2

        # Advance past key1's expiry
        with cache_with_timer.timer as set_time:
            set_time.__enter__()
            cache_with_timer.time = 109  # key1 expires at 110
            keys = list(cache_with_timer)
            assert key1 not in keys
            assert key2 in keys


class TestTTLCacheDifferentialModel:
    """Hypothesis-based differential tests comparing TTLCache against a reference implementation."""

    @given(st.lists(st.integers(min_value=-100, max_value=100), min_size=1, max_size=10))
    def test_consistency_set_and_get(self, operations):
        """Set/get operations should produce consistent results between TTLCache and reference."""
        timer = FakeTimer(initial=0)
        cache = TTLCache(maxsize=100, ttl=50, timer=timer)
        
        ref = {}
        ref_timer = FakeTimer(initial=0)
        ref_cache = {"maxsize": 100, "ttl": 50}
        
        for i, op in enumerate(operations):
            if op == "set":
                key = f"k{i}"
                val = i
                cache[key] = val
                
                # Reference model
                ref_timer.tick()
                if len(ref) >= ref_cache["maxsize"]:
                    # Remove oldest (simple LRU)
                    old_key = next(iter(ref))
                    del ref[old_key]
                ref[key] = (ref_timer.time + ref_cache["ttl"], val)
                
            elif op == "get":
                key = f"k{i}"
                try:
                    _ = cache[key]
                    # Check in reference
                    expires, val = ref.get(key)
                    if expires is None or ref_timer.time >= expires:
                        assert key not in cache, f"Key {key} expired in cache but not in ref"
                    else:
                        assert key in cache, f"Key {key} should be in cache"
                        assert cache[key] == val
                except KeyError:
                    expires, val = ref.get(key)
                    assert expires is None or ref_timer.time >= expires, \
                        f"Key {key} should exist in cache"

    @given(st.lists(st.integers(min_value=0, max_value=20), min_size=1, max_size=15))
    def test_contains_consistency(self, times):
        """Contains checks should be consistent between TTLCache and reference."""
        timer = FakeTimer(initial=0)
        cache = TTLCache(maxsize=50, ttl=10, timer=timer)
        
        ref = {}
        ref_timer = FakeTimer(initial=0)
        
        # Insert some keys
        for i in range(3):
            cache[f"k{i}"] = i
            ref[f"k{i}"] = (ref_timer.time + 10, i)
            ref_timer.tick()
        
        # Test contains at various times
        for t_idx, t_val in enumerate(times):
            timer.time = t_val
            ref_timer.time = t_val
            
            for i in range(3):
                key = f"k{i}"
                expected_in_ref = ref_timer.time < ref[key][0]
                in_cache = key in cache
                
                assert in_cache == expected_in_ref, \
                    f"At time {t_val}, key {key}: cache={in_cache}, ref={expected_in_ref}"


class TestTTLCacheEdgeCases:
    """Tests for edge cases like empty cache, single element, etc."""

    def test_empty_cache_iter(self):
        """Iterating over empty cache should yield nothing."""
        cache = TTLCache(maxsize=5, ttl=10, timer=FakeTimer())
        assert list(cache) == []

    def test_empty_cache_len(self):
        """Len of empty cache should be 0."""
        cache = TTLCache(maxsize=5, ttl=10, timer=FakeTimer())
        assert len(cache) == 0

    def test_single_item_expiry(self):
        """Single item should expire correctly."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=1, ttl=5, timer=timer)
        
        with cache.timer as set_time:
            set_time.__enter__()
            cache.time = 100
            cache["key"] = "value"
            assert len(cache) == 1

        # After expiry
        with cache.timer as set_time:
            set_time.__enter__()
            cache.time = 106
            assert len(cache) == 0
            assert "key" not in cache

    def test_maxsize_with_expiry(self):
        """Cache should evict based on both size and expiry."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=2, ttl=5, timer=timer)
        
        with cache.timer as set_time:
            set_time.__enter__()
            cache.time = 100
            cache["k1"] = 1
            cache["k2"] = 2
            assert len(cache) == 2

        # k1 expires first
        with cache.timer as set_time:
            set_time.__enter__()
            cache.time = 106
            # k1 should be gone due to expiry
            assert "k1" not in cache
            assert "k2" in cache
            assert len(cache) == 1

    def test_popitem_on_non_empty(self):
        """popitem should remove and return LRU non-expired item."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=3, ttl=10, timer=timer)
        
        with cache.timer as set_time:
            set_time.__enter__()
            cache.time = 100
            cache["a"] = 1
            cache["b"] = 2
            cache["c"] = 3

        # Get and verify popitem returns LRU
        key, value = cache.popitem()
        assert key == "a"  # First inserted, LRU
        assert value == 1
        assert len(cache) == 2

    def test_popitem_empty_raises(self):
        """popitem on empty cache should raise KeyError."""
        cache = TTLCache(maxsize=1, ttl=10, timer=FakeTimer())
        with pytest.raises(KeyError, match="TTLCache is empty"):
            cache.popitem()

    def test_pickle_and_restore(self):
        """Pickled cache should restore correctly."""
        import copy
        timer = FakeTimer(initial=100)
        cache = TTLCache(maxsize=5, ttl=10, timer=timer)
        
        with cache.timer as set_time:
            set_time.__enter__()
            cache.time = 100
            cache["x"] = 10
            cache["y"] = 20

        # Pickle and unpickle
        state = cache.__reduce_ex__(2)[1]
        new_cache = object.__new__(TTLCache)
        new_cache.__setstate__(state)
        
        # Verify structure
        assert len(new_cache) == 2
        assert "x" in new_cache
        assert "y" in new_cache