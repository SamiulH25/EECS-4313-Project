"""Tests for cachetools.func._UnboundTTLCache.__init__ and maxsize."""
from cachetools import *  # noqa: F401,F403

import math
from time import monotonic as real_monotonic
import pytest
from hypothesis import given, strategies as st
import collections


# Reference implementation of a TTL cache using a simple dict with timestamps
class RefTTLCache:
    """Reference TTL cache implementation."""
    
    def __init__(self, maxsize=None, ttl=None):
        self._store = {}
        self._timestamps = {}
        self.maxsize = maxsize
        self.ttl = ttl
    
    def get(self, key, default=None):
        if key not in self._store:
            return default
        timestamp = self._timestamps[key]
        now = real_monotonic()
        if now - timestamp > self.ttl:
            del self._store[key]
            del self._timestamps[key]
            return default
        return self._store[key]
    
    def set(self, key, value, ttl_override=None):
        effective_ttl = ttl_override if ttl_override is not None else self.ttl
        self._store[key] = value
        self._timestamps[key] = real_monotonic() + effective_ttl
        # Evict LRU items if over capacity
        while len(self._store) > self.maxsize:
            lru_key = min(self._store.keys(), key=lambda k: self._timestamps[k])
            del self._store[lru_key]
            del self._timestamps[lru_key]
    
    def contains(self, key):
        if key not in self._store:
            return False
        timestamp = self._timestamps[key]
        now = real_monotonic()
        if now - timestamp > self.ttl:
            return False
        return True
    
    def delete(self, key):
        self._store.pop(key, None)
        self._timestamps.pop(key, None)
    
    def clear(self):
        self._store.clear()
        self._timestamps.clear()


def fake_timer():
    """Return a counter-based timer that starts at 0."""
    counter = [0.0]
    def timer():
        result = counter[0]
        counter[0] += 0.001  # Advance by 1ms each call
        return result
    return timer


class TestUnboundTTLCacheInit:
    """Tests for _UnboundTTLCache.__init__ method."""
    
    @pytest.mark.parametrize("ttl_value", [0, 1, 60, 3600, 1e-3, 1e6])
    def test_init_accepts_various_ttl_values(self, ttl_value):
        """Test that __init__ accepts various TTL values including edge cases."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=ttl_value, timer=timer)
        
        assert cache.ttl == ttl_value
        assert cache.maxsize is None
    
    def test_init_with_none_ttl_raises_type_error(self):
        """Test that None TTL raises TypeError (expected behavior)."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        with pytest.raises(TypeError):
            _UnboundTTLCache(ttl=None, timer=timer)
    
    def test_init_defaults_to_inf_maxsize(self):
        """Test that maxsize defaults to infinity when not specified."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=100, timer=timer)
        
        assert cache.maxsize == float('inf')
    
    def test_init_does_not_require_explicit_maxsize(self):
        """Test that we can create an instance without specifying maxsize."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=5, timer=timer)
        
        assert cache.maxsize is None or cache.maxsize == float('inf')
    
    def test_init_preserves_timer_function(self):
        """Test that the provided timer function is preserved."""
        custom_timer = lambda: 42.0
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=custom_timer)
        
        assert cache.timer() == 42.0


class TestUnboundTTLCacheMaxsizeProperty:
    """Tests for _UnboundTTLCache.maxsize property."""
    
    def test_maxsize_is_property_returns_none(self):
        """Test that maxsize returns None as documented."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        
        assert cache.maxsize is None
    
    def test_maxsize_cannot_be_set(self):
        """Test that maxsize cannot be assigned to (it's a read-only property)."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        
        with pytest.raises(AttributeError):
            cache.maxsize = 100
    
    def test_maxsize_consistent_across_instances(self):
        """Test that all instances have consistent maxsize behavior."""
        timer1 = fake_timer()
        timer2 = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache1 = _UnboundTTLCache(ttl=5, timer=timer1)
        cache2 = _UnboundTTLCache(ttl=10, timer=timer2)
        cache3 = _UnboundTTLCache(ttl=30, timer=timer2)
        
        assert cache1.maxsize is None
        assert cache2.maxsize is None
        assert cache3.maxsize is None
    
    def test_maxsize_vs_infinite_behavior(self):
        """Test that maxsize=None behaves like infinite capacity."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=100, timer=timer)
        
        # Should be able to add many items without eviction
        for i in range(1000):
            cache.set(f"key_{i}", f"value_{i}")
        
        # All keys should still be present (within TTL)
        for i in range(1000):
            assert cache.get(f"key_{i}") == f"value_{i}"


class TestUnboundTTLCacheBehaviorWithTTL:
    """Tests for TTL expiration behavior."""
    
    def test_item_expires_after_ttl_seconds(self):
        """Test that items expire after their TTL has passed."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=0.1, timer=timer)
        
        cache.set("key", "value")
        assert cache.get("key") == "value"
        
        # Advance timer past TTL
        timer()[0] = timer()[0] + 0.2
        
        assert cache.get("key") is None
    
    def test_item_accessible_before_ttl_expires(self):
        """Test that items are accessible before TTL expires."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=1.0, timer=timer)
        
        cache.set("key", "value")
        assert cache.get("key") == "value"
        assert cache.contains("key") is True
    
    def test_exact_boundary_at_ttl(self):
        """Test behavior exactly at TTL boundary."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=0.01, timer=timer)
        
        cache.set("key", "value")
        
        # At exact TTL boundary - item should be expired
        timer()[0] = timer()[0] + 0.01
        
        assert cache.get("key") is None
        assert cache.contains("key") is False
    
    def test_subtle_below_ttl_boundary(self):
        """Test behavior just below TTL boundary."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=0.01, timer=timer)
        
        cache.set("key", "value")
        
        # Just below TTL boundary
        timer()[0] = timer()[0] + 0.0099
        
        assert cache.get("key") == "value"
        assert cache.contains("key") is True


class TestUnboundTTLCacheEvictionStrategy:
    """Tests for eviction strategy when cache would grow unbounded."""
    
    def test_no_eviction_when_unbounded(self):
        """Test that no eviction occurs when maxsize is effectively infinite."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=100, timer=timer)
        
        # Add many items
        for i in range(100):
            cache.set(f"k{i}", f"v{i}")
        
        # Check all items are present
        for i in range(100):
            assert cache.get(f"k{i}") == f"v{i}"
    
    def test_lru_eviction_when_over_capacity_with_finite_maxsize(self):
        """Test that LRU eviction happens when finite maxsize is used."""
        timer = fake_timer()
        from cachetools.func import TTLCache
        
        cache = TTLCache(maxsize=2, ttl=100, timer=timer)
        
        cache.set("a", "1")
        cache.set("b", "2")
        
        # Access 'a' to make it recently used
        cache.get("a")
        
        # Add 'c', should evict 'b' (least recently used)
        cache.set("c", "3")
        
        assert cache.get("a") == "1"
        assert cache.get("b") is None
        assert cache.get("c") == "3"


class TestUnboundTTLCacheContainsAndGetItemConsistency:
    """Tests for consistency between 'in' operator and __getitem__."""
    
    def test_contains_agrees_with_getitem_success(self):
        """Test that 'k in c' agrees with c[k] succeeding."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        cache.set("key", "value")
        
        try:
            cache["key"]
            reachable = True
        except KeyError:
            reachable = False
        
        assert ("key" in cache) == reachable
    
    def test_contains_agrees_with_getitem_expired(self):
        """Test that 'k in c' agrees with c[k] raising KeyError for expired items."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=0.01, timer=timer)
        cache.set("key", "value")
        
        # Expire the item
        timer()[0] = timer()[0] + 0.02
        
        try:
            cache["key"]
            reachable = True
        except KeyError:
            reachable = False
        
        assert ("key" in cache) == reachable
    
    def test_contains_agrees_with_list_conversion(self):
        """Test that 'k in c' agrees with k being in list(c)."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        cache.set("a", "1")
        cache.set("b", "2")
        
        assert ("a" in cache) == ("a" in list(cache))
        assert ("b" in cache) == ("b" in list(cache))
        assert ("c" not in cache) == ("c" not in list(cache))


class TestUnboundTTLCacheMetamorphic:
    """Metamorphic tests checking state restoration and ordering."""
    
    def test_insert_then_delete_restores_state(self):
        """Test that inserting then deleting restores original state."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        
        cache.set("key", "value")
        initial_len = len(cache)
        
        cache.delete("key")
        
        assert cache.get("key") is None
        assert len(cache) <= initial_len
    
    def test_order_of_insertion_preserved_in_iteration(self):
        """Test that iteration order respects insertion order."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        
        for i in range(5):
            cache.set(f"key_{i}", f"value_{i}")
        
        keys = list(cache)
        expected = ["key_0", "key_1", "key_2", "key_3", "key_4"]
        
        assert keys == expected
    
    def test_multiple_operations_same_result(self):
        """Test that multiple operations produce same results."""
        timer = fake_timer()
        from cachetools.func import _UnboundTTLCache
        
        cache = _UnboundTTLCache(ttl=10, timer=timer)
        
        for i in range(10):
            cache.set(f"k{i}", f"v{i}")
        
        results1 = {k: cache.get(k) for k in cache}
        results2 = {k: cache.get(k) for k in cache}
        
        assert results1 == results2


@given(st.lists(st.integers(min_value=-100, max_value=100), max_size=20))
def test_random_sequence_operations(random_keys):
    """Hypothesis test: random sequence of operations on cache."""
    timer = fake_timer()
    from cachetools.func import _UnboundTTLCache
    
    cache = _UnboundTTLCache(ttl=10, timer=timer)
    
    # Build reference model
    ref_cache = RefTTLCache(maxsize=None, ttl=10)
    
    for key in random_keys:
        val = f"value_for_{key}"
        cache.set(key, val)
        ref_cache.set(key, val)
    
    # Verify all keys match
    for key in random_keys:
        cached_val = cache.get(key)
        ref_val = ref_cache.get(key)
        
        # Both should agree (or both be None due to TTL)
        assert cached_val == ref_val, f"Mismatch for key {key}: got {cached_val}, expected {ref_val}"


@given(st.lists(st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=126)), max_size=15))
def test_random_string_keys(strings):
    """Hypothesis test: random string keys with various values."""
    timer = fake_timer()
    from cachetools.func import _UnboundTTLCache
    
    cache = _UnboundTTLCache(ttl=10, timer=timer)
    
    # Build reference model
    ref_cache = RefTTLCache(maxsize=None, ttl=10)
    
    for s in strings:
        cache.set(s, s.upper())
        ref_cache.set(s, s.upper())
    
    for s in strings:
        cached_val = cache.get(s)
        ref_val = ref_cache.get(s)
        
        assert cached_val == ref_val, f"Mismatch for key '{s}': got {cached_val}, expected {ref_val}"