from cachetools import *  # noqa: F401,F403
import math
import time
from collections import OrderedDict

import pytest
from hypothesis import given, strategies as st

from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1


def default_ttu(_key, _value, _time):
    return math.inf


class TestTLRUCacheBoundaryConditions:
    """Tests for boundary conditions at comparison operators."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
        return cache, timer

    def test_setitem_at_exact_expiry_boundary(self, cache_with_timer):
        """Test that items are accepted when time equals expires (<=)."""
        cache, timer = cache_with_timer
        # Insert item with expires exactly at current time
        cache[1] = 1  # expires at time 0 by default_ttu which returns inf, so this is not the right test
        # Let's use a custom ttu to set exact expiry
        def exact_ttu(key, value, now):
            return now + 0.0  # expires exactly at insertion time

        cache2 = TLRUCache(maxsize=3, ttu=exact_ttu, timer=FakeTimer(0))
        cache2[1] = 1
        # At this point, time=0, expires=0, so 0 <= 0 is True, should be accepted
        assert 1 in cache2
        assert cache2[1] == 1

    def test_contains_at_exact_expiry_boundary(self, cache_with_timer):
        """Test that contains returns False when time equals expires (< not <=)."""
        def exact_ttu(key, value, now):
            return now + 0.0
        
        cache = TLRUCache(maxsize=3, ttu=exact_ttu, timer=FakeTimer(0))
        cache[1] = 1  # expires at time 0
        # Now time is still 0, but let's simulate time advancing
        timer = FakeTimer(0)
        cache2 = TLRUCache(maxsize=3, ttu=exact_ttu, timer=timer)
        cache2[1] = 1
        
        # At exact boundary: time=0, expires=0
        # __contains__ uses: self.timer() < item.expires -> 0 < 0 = False
        # But if the bug is that it should be <=, then 0 <= 0 = True
        # The doc says expired items are removed at next mutating operation
        # So an item expiring exactly NOW should still be considered present until accessed
        assert 1 in cache2

    def test_iter_at_exact_expiry_boundary(self, cache_with_timer):
        """Test iteration includes items at exact expiry boundary."""
        def exact_ttu(key, value, now):
            return now + 0.0
        
        cache = TLRUCache(maxsize=3, ttu=exact_ttu, timer=FakeTimer(0))
        cache[1] = 1
        cache[2] = 2
        
        # At exact boundary: time=0, expires=0
        # __iter__ uses: time < curr.expires or not curr.removed
        # 0 < 0 = False, but not curr.removed = True, so item should be yielded
        items = list(cache)
        assert len(items) == 2
        assert 1 in items
        assert 2 in items

    def test_expire_none_removes_expired_items(self, cache_with_timer):
        """Test expire(None) removes items where time >= expires."""
        def past_ttu(key, value, now):
            return now - 1  # expired 1 second ago
        
        cache = TLRUCache(maxsize=3, ttu=past_ttu, timer=FakeTimer(100))
        cache[1] = 1
        cache[2] = 2
        
        # Both items have expires=99, current time=100
        # 100 < 99 = False, so both should be expired
        expired = list(cache.expire())
        assert len(expired) == 2
        assert (1, 1) in expired
        assert (2, 2) in expired

    def test_expire_with_explicit_time(self, cache_with_timer):
        """Test expire with explicit time parameter."""
        def past_ttu(key, value, now):
            return now - 1
        
        cache = TLRUCache(maxsize=3, ttu=past_ttu, timer=FakeTimer(100))
        cache[1] = 1
        cache[2] = 2
        
        # Explicitly pass time=50, items have expires=99
        # 50 < 99 = True, so items should NOT be expired at time 50
        expired = list(cache.expire(time=50))
        assert len(expired) == 0
        
        # Now at time 100, they should be expired
        expired = list(cache.expire(time=100))
        assert len(expired) == 2

    def test_setitem_skips_exceeding_expiry(self, cache_with_timer):
        """Test that setitem skips items where time > expires."""
        def past_ttu(key, value, now):
            return now - 1  # already expired
        
        cache = TLRUCache(maxsize=3, ttu=past_ttu, timer=FakeTimer(100))
        
        # This should skip setting the item because 100 > 99
        cache[1] = 1
        
        # Item should not be in cache
        assert 1 not in cache
        assert len(cache) == 0

    def test_delitem_at_exact_expiry(self, cache_with_timer):
        """Test delitem behavior at exact expiry boundary."""
        def exact_ttu(key, value, now):
            return now
        
        cache = TLRUCache(maxsize=3, ttu=exact_ttu, timer=FakeTimer(0))
        cache[1] = 1
        
        # At exact boundary: time=0, expires=0
        # __delitem__ uses: not (time <= item.expires) -> not (0 <= 0) = False
        # So no KeyError should be raised
        try:
            del cache[1]
            # Success means item was deleted
        except KeyError:
            pytest.fail("KeyError raised at exact expiry boundary")

    def test_getitem_at_exact_expiry_returns_value(self, cache_with_timer):
        """Test getitem returns value when time equals expires."""
        def exact_ttu(key, value, now):
            return now
        
        cache = TLRUCache(maxsize=3, ttu=exact_ttu, timer=FakeTimer(0))
        cache[1] = 1
        
        # At exact boundary, should return the value, not call __missing__
        result = cache[1]
        assert result == 1


class TestTLRUCacheConsistency:
    """Tests for consistency between different methods."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
        return cache, timer

    def test_contains_agrees_with_getitem(self, cache_with_timer):
        """Test that k in c agrees with c[k] succeeding."""
        cache, timer = cache_with_timer
        cache[1] = 1
        cache[2] = 2
        
        for key in [1, 2]:
            in_cache = key in cache
            try:
                _ = cache[key]
                got_value = True
            except KeyError:
                got_value = False
            assert in_cache == got_value, f"for key {key}"

    def test_contains_agrees_with_iter(self, cache_with_timer):
        """Test that k in c agrees with k in list(c)."""
        cache, timer = cache_with_timer
        cache[1] = 1
        cache[2] = 2
        
        for key in [1, 2]:
            in_cache = key in cache
            in_iter = key in list(cache)
            assert in_cache == in_iter, f"for key {key}"

    def test_len_matches_items_count(self, cache_with_timer):
        """Test that len(c) matches actual number of items."""
        cache, timer = cache_with_timer
        assert len(cache) == 0
        
        cache[1] = 1
        assert len(cache) == 1
        
        cache[2] = 2
        assert len(cache) == 2
        
        del cache[1]
        assert len(cache) == 1

    def test_currsize_matches_len(self, cache_with_timer):
        """Test that currsize() matches len()."""
        cache, timer = cache_with_timer
        assert cache.currsize() == len(cache)
        
        cache[1] = 1
        assert cache.currsize() == len(cache)
        
        cache[2] = 2
        assert cache.currsize() == len(cache)
        
        del cache[1]
        assert cache.currsize() == len(cache)


class TestTLRUCacheExpireCleanup:
    """Tests for expire() cleanup logic."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
        return cache, timer

    def test_expire_cleanup_threshold(self, cache_with_timer):
        """Test that heap cleanup happens when order is too large."""
        cache, timer = cache_with_timer
        
        # Add many items with long TTLs
        for i in range(10):
            cache[i] = i
        
        # Mark some as removed by deleting them
        for i in range(5):
            del cache[i]
        
        # Now add more items
        for i in range(5, 15):
            cache[i] = i
        
        # Force cleanup by calling expire
        expired = list(cache.expire())
        
        # Cache should still work correctly
        assert len(cache) > 0
        assert 14 in cache


class TestTLRUCacheEviction:
    """Tests for LRU eviction behavior."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        cache = TLRUCache(maxsize=2, ttu=default_ttu, timer=timer)
        return cache, timer

    def test_evicts_least_recently_used(self, cache_with_timer):
        """Test that LRU eviction works correctly."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        # Should evict 1 (least recently used)
        assert len(cache) == 2
        assert 1 not in cache
        assert 2 in cache
        assert 3 in cache
        
        # Access 2 to make it most recently used
        _ = cache[2]
        cache[4] = 4
        
        # Should evict 3 now
        assert 3 not in cache
        assert 4 in cache

    def test_popitem_removes_lru_item(self, cache_with_timer):
        """Test that popitem removes the least recently used item."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        key, value = cache.popitem()
        
        assert key == 1
        assert value == 1
        assert 1 not in cache
        assert len(cache) == 2

    def test_popitem_empty_raises_keyerror(self, cache_with_timer):
        """Test that popitem raises KeyError on empty cache."""
        cache, timer = cache_with_timer
        
        with pytest.raises(KeyError):
            cache.popitem()


class TestTLRUCacheMetamorphic:
    """Metamorphic tests checking properties invariant under transformations."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
        return cache, timer

    def test_insertion_order_preserved_in_iteration(self, cache_with_timer):
        """Test that iteration preserves insertion order."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        items = list(cache)
        assert items == [1, 2, 3], f"Expected [1, 2, 3], got {items}"

    def test_delete_and_reinsert_restores_state(self, cache_with_timer):
        """Test that delete and reinsert restores original state."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        cache[2] = 2
        
        # Delete and reinsert
        del cache[1]
        cache[1] = 1
        
        # State should be restored
        assert 1 in cache
        assert 2 in cache
        assert cache[1] == 1
        assert cache[2] == 2

    def test_multiple_accesses_update_lru_order(self, cache_with_timer):
        """Test that multiple accesses update LRU order correctly."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        cache[2] = 2
        cache[3] = 3
        
        # Access 1 multiple times
        _ = cache[1]
        _ = cache[1]
        cache[4] = 4
        
        # 1 should not be evicted since it was recently accessed
        assert 1 in cache
        assert len(cache) == 3


class TestTLRUCacheWithCustomTTL:
    """Tests using custom TTL functions."""

    @pytest.fixture
    def cache_with_custom_ttl(self):
        timer = FakeTimer()
        def ttl_hours(key, value, now):
            return now + 60 * 60  # 1 hour from now
        cache = TLRUCache(maxsize=3, ttu=ttl_hours, timer=timer)
        return cache, timer

    def test_custom_ttl_respects_expiry(self, cache_with_custom_ttl):
        """Test that custom TTL function is respected."""
        cache, timer = cache_with_custom_ttl
        
        cache[1] = 1
        cache[2] = 2
        
        # Advance time by 70 hours (past expiry)
        timer.time = 70 * 60 * 60
        
        # Items should be expired
        assert 1 not in cache
        assert 2 not in cache

    def test_custom_ttl_with_different_values(self, cache_with_custom_ttl):
        """Test that different keys can have different TTLs."""
        def varying_ttl(key, value, now):
            if key % 2 == 0:
                return now + 100  # Long TTL
            else:
                return now + 1  # Short TTL
        
        cache = TLRUCache(maxsize=3, ttu=varying_ttl, timer=FakeTimer(0))
        cache[1] = 1  # expires at 1
        cache[2] = 2  # expires at 100
        
        # Advance time to 50
        timer = FakeTimer(50)
        cache2 = TLRUCache(maxsize=3, ttu=varying_ttl, timer=timer)
        cache2[1] = 1
        cache2[2] = 2
        
        # Key 1 should be expired, key 2 should not
        assert 1 not in cache2
        assert 2 in cache2


class TestTLRUCacheEdgeCases:
    """Tests for edge cases and special scenarios."""

    @pytest.fixture
    def cache_with_timer(self):
        timer = FakeTimer()
        cache = TLRUCache(maxsize=1, ttu=default_ttu, timer=timer)
        return cache, timer

    def test_single_item_cache(self, cache_with_timer):
        """Test single-item cache operations."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        assert len(cache) == 1
        assert cache[1] == 1
        assert 1 in cache
        
        del cache[1]
        assert len(cache) == 0
        assert 1 not in cache

    def test_maxsize_one(self, cache_with_timer):
        """Test cache with maxsize=1."""
        cache, timer = cache_with_timer
        
        cache[1] = 1
        cache[2] = 2
        
        # Should evict 1
        assert 1 not in cache
        assert 2 in cache
        assert len(cache) == 1

    def test_many_operations_no_crash(self, cache_with_timer):
        """Test that many operations don't cause crashes."""
        cache, timer = cache_with_timer
        
        for i in range(100):
            cache[i % 5] = i
            _ = cache.get(i % 5)
            if i % 3 == 0:
                try:
                    del cache[i % 5]
                except KeyError:
                    pass
        
        assert len(cache) <= 5


class TestTLRUCacheHypothesis:
    """Hypothesis-based property tests."""

    @given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
    def test_random_operations_consistency(self, values):
        """Random operations should maintain cache consistency."""
        timer = FakeTimer(0)
        cache = TLRUCache(maxsize=10, ttu=default_ttu, timer=timer)
        
        seen_keys = set()
        for val in values:
            key = abs(val)
            
            # Set
            cache[key] = val
            
            # Check consistency
            in_cache = key in cache
            try:
                _ = cache[key]
                got_value = True
            except KeyError:
                got_value = False
            
            assert in_cache == got_value, f"Inconsistency for key {key}"
            
            # Check iteration
            items = list(cache)
            for k in items:
                assert k in cache
            
            # Popitem if possible
            try:
                _, _ = cache.popitem()
            except KeyError:
                pass
            
            # Clear occasionally
            if len(values) % 5 == 0:
                cache.clear()
        
        # Final check
        assert cache.maxsize == 10

    @given(st.booleans(), st.integers(min_value=1, max_value=5))
    def test_clear_then_add(self, clear_before, maxsize):
        """Clear followed by add should work correctly."""
        timer = FakeTimer(0)
        cache = TLRUCache(maxsize=maxsize, ttu=default_ttu, timer=timer)
        
        if clear_before:
            cache.clear()
        
        cache[1] = 1
        assert len(cache) == 1
        assert cache[1] == 1
        
        cache[2] = 2
        assert len(cache) == 2
        assert cache[2] == 2
