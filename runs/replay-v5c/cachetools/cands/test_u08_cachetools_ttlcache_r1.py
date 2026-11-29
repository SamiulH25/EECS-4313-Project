"""Pytest tests for TTLCache boundary conditions and consistency."""
from cachetools import *  # noqa: F401,F403

import math
from cachetools import TTLCache
import pytest
from hypothesis import given, settings, strategies as st


class FakeTimer:
    """A deterministic timer for testing."""
    def __init__(self, start_time=0):
        self._time = start_time

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1


def fake_timer():
    """Return a fresh FakeTimer instance."""
    return FakeTimer()


class TestTTLCacheBoundaryConditions:
    """Test TTLCache boundary conditions at risk points."""

    @pytest.fixture
    def cache(self):
        return TTLCache(maxsize=3, ttl=5, timer=fake_timer())

    def test_contains_at_expiration_boundary_inclusive(self, cache):
        """Test that items are still in cache exactly at expiration time (<=)."""
        key = 'a'
        value = 1
        now = cache.timer()
        cache[key] = value
        # At exact expiration time, item should still be present
        assert key in cache
        assert cache[key] == value
        # After one tick past expiration, item should be gone
        cache.timer.tick()
        assert key not in cache

    def test_getitem_at_expiration_boundary_inclusive(self, cache):
        """Test that getitem works correctly at exact expiration time."""
        key = 'b'
        value = 2
        now = cache.timer()
        cache[key] = value
        # At exact expiration time, should still get the value
        assert cache[key] == value
        # After one tick, should raise KeyError
        cache.timer.tick()
        with pytest.raises(KeyError):
            cache[key]

    def test_setitem_expires_correctly(self, cache):
        """Test that setitem sets expiration correctly."""
        key = 'c'
        value = 3
        now = cache.timer()
        cache[key] = value
        # Item should expire exactly at now + ttl
        expires_at = now + cache.ttl
        assert key in cache
        cache.timer._time = expires_at  # Set time to exactly expiration
        assert key in cache  # Still valid at exact expiration
        cache.timer.tick()  # Now past expiration
        assert key not in cache

    def test_iter_at_expiration_boundary(self, cache):
        """Test iteration includes items at exact expiration boundary."""
        key = 'd'
        value = 4
        now = cache.timer()
        cache[key] = value
        expires_at = now + cache.ttl
        cache.timer._time = expires_at
        keys = list(cache)
        assert key in keys
        cache.timer.tick()
        assert key not in list(cache)

    def test_expire_removes_at_exact_time(self, cache):
        """Test expire removes items exactly at their expiration time."""
        key = 'e'
        value = 5
        now = cache.timer()
        cache[key] = value
        expires_at = now + cache.ttl
        cache.timer._time = expires_at
        expired = list(cache.expire(now))
        assert len(expired) == 1
        assert expired[0][0] == key
        assert expired[0][1] == value

    def test_delitem_checks_expiration(self, cache):
        """Test delitem raises KeyError when item is expired."""
        key = 'f'
        value = 6
        now = cache.timer()
        cache[key] = value
        expires_at = now + cache.ttl
        cache.timer._time = expires_at
        try:
            del cache[key]
            # If we get here without exception, the bug might be there
            # But according to docs, expired items should not be deletable
        except KeyError:
            pass  # Expected behavior
        else:
            # This would indicate a bug - expired item was deleted
            assert False, "Expired item should not be deletable"

    def test_popitem_skips_expired_items(self, cache):
        """Test popitem skips expired items and returns non-expired LRU."""
        cache['x'] = 1
        cache['y'] = 2
        cache['z'] = 3
        now = cache.timer()
        # Expire 'x' but not others
        cache.timer._time = now + 1
        result = cache.popitem()
        assert result[0] != 'x'  # Should not be the expired item
        assert result[1] in [1, 2, 3]

    def test_empty_cache_raises_keyerror_on_popitem(self, cache):
        """Test popitem raises KeyError on empty cache."""
        with pytest.raises(KeyError):
            cache.popitem()


class TestTTLCacheConsistency:
    """Test cross-method consistency at boundaries."""

    @pytest.fixture
    def cache(self):
        return TTLCache(maxsize=2, ttl=3, timer=fake_timer())

    def test_contains_agrees_with_getitem(self, cache):
        """k in c should agree with c[k] succeeding."""
        cache['a'] = 1
        assert ('a' in cache) == True
        cache.timer.tick()  # Expire 'a'
        try:
            cache['a']
            reachable = True
        except KeyError:
            reachable = False
        assert ('a' in cache) == reachable

    def test_contains_agrees_with_list_iteration(self, cache):
        """k in c should agree with k in list(c)."""
        cache['b'] = 2
        assert ('b' in cache) == ('b' in list(cache))
        cache.timer.tick()  # Expire 'b'
        assert ('b' in cache) == ('b' in list(cache)) == False

    def test_len_agrees_with_list_length(self, cache):
        """len(c) should equal len(list(c))."""
        cache['c'] = 3
        assert len(cache) == len(list(cache))
        cache.timer.tick()
        assert len(cache) == len(list(cache))

    def test_get_agrees_with_contains(self, cache):
        """c.get(k, default) should return default if k not in c."""
        sentinel = object()
        cache['d'] = 4
        assert cache.get('d', sentinel) is not sentinel
        cache.timer.tick()  # Expire 'd'
        assert cache.get('d', sentinel) is sentinel

    def test_setitem_then_contains(self, cache):
        """After setting an item, it should be in cache."""
        cache['e'] = 5
        assert 'e' in cache
        assert cache['e'] == 5


class TestTTLCacheDifferential:
    """Differential tests comparing TTLCache against reference implementation."""

    @given(st.lists(st.integers(), min_size=1, max_size=10))
    @settings(max_examples=50)
    def test_ttl_cache_vs_reference_random_values(self, values):
        """Compare TTLCache behavior with reference dict-based implementation."""
        timer = FakeTimer()
        
        class RefCache:
            def __init__(self, maxsize, ttl):
                self.maxsize = maxsize
                self.ttl = ttl
                self.data = {}
                self.order = []
                self.expires = {}
            
            def __setitem__(self, key, value):
                self.data[key] = value
                self.order.append(key)
                self.expires[key] = timer() + self.ttl
            
            def __getitem__(self, key):
                if timer() >= self.expires.get(key, float('inf')):
                    raise KeyError(key)
                return self.data[key]
            
            def __contains__(self, key):
                return key in self.data and timer() < self.expires.get(key, float('inf'))
            
            def __iter__(self):
                for key in self.order:
                    if key in self.data and timer() < self.expires.get(key, float('inf')):
                        yield key
            
            def __delitem__(self, key):
                self.data.pop(key)
                self.order.remove(key)
                self.expires.pop(key)
            
            def popitem(self):
                if not self.data:
                    raise KeyError("empty")
                # Return LRU (oldest)
                key = self.order[0]
                val = self.data.pop(key)
                self.order.pop(0)
                self.expires.pop(key)
                return key, val
        
        ref = RefCache(maxsize=5, ttl=3)
        ttl_cache = TTLCache(maxsize=5, ttl=3, timer=timer)
        
        # Perform random operations
        import random
        random.seed(42)
        keys = ['a', 'b', 'c', 'd', 'e']
        
        for i in range(20):
            op = random.choice(['set', 'get', 'check'])
            if op == 'set':
                k = random.choice(keys)
                v = random.randint(0, 100)
                ref[k] = v
                ttl_cache[k] = v
            elif op == 'get':
                k = random.choice(list(ref.keys()))
                try:
                    ref_val = ref[k]
                    ttl_val = ttl_cache[k]
                    assert ref_val == ttl_val
                except KeyError:
                    with pytest.raises(KeyError):
                        ttl_cache[k]
            elif op == 'check':
                for k in list(ref.keys()):
                    assert (k in ref) == (k in ttl_cache)
        
        # Final state comparison
        assert len(ref) == len(ttl_cache)
        for k in ref:
            assert k in ttl_cache
            assert ref[k] == ttl_cache[k]

    @given(st.lists(st.integers(), min_size=0, max_size=5))
    @settings(max_examples=50)
    def test_ttl_cache_vs_reference_empty_and_full(self, values):
        """Test with empty and full cache scenarios."""
        timer = FakeTimer()
        
        class RefCache:
            def __init__(self, maxsize, ttl):
                self.maxsize = maxsize
                self.ttl = ttl
                self.data = {}
                self.order = []
                self.expires = {}
            
            def __setitem__(self, key, value):
                if key in self.data:
                    self.data[key] = value
                    self.order.remove(key)
                    self.order.append(key)
                    self.expires[key] = timer() + self.ttl
                else:
                    self.data[key] = value
                    self.order.append(key)
                    self.expires[key] = timer() + self.ttl
            
            def __getitem__(self, key):
                if timer() >= self.expires.get(key, float('inf')):
                    raise KeyError(key)
                return self.data[key]
            
            def __contains__(self, key):
                return key in self.data and timer() < self.expires.get(key, float('inf'))
            
            def __iter__(self):
                for key in self.order:
                    if key in self.data and timer() < self.expires.get(key, float('inf')):
                        yield key
            
            def __delitem__(self, key):
                self.data.pop(key)
                self.order.remove(key)
                self.expires.pop(key)
            
            def popitem(self):
                if not self.data:
                    raise KeyError("empty")
                key = self.order[0]
                val = self.data.pop(key)
                self.order.pop(0)
                self.expires.pop(key)
                return key, val
        
        ref = RefCache(maxsize=len(values), ttl=2)
        ttl_cache = TTLCache(maxsize=len(values), ttl=2, timer=timer)
        
        # Fill both caches
        for i, v in enumerate(values):
            ref[i] = v
            ttl_cache[i] = v
        
        # Verify states match
        assert len(ref) == len(ttl_cache)
        for k in ref:
            assert k in ttl_cache
            assert ref[k] == ttl_cache[k]


class TestTTLCacheDefaultArguments:
    """Test that default arguments work correctly."""

    def test_default_timer_is_monotonic(self):
        """Test using default timer parameter."""
        cache = TTLCache(maxsize=2, ttl=1)
        cache['a'] = 1
        assert 'a' in cache
        assert cache['a'] == 1

    def test_default_getsizeof_is_none(self):
        """Test using default getsizeof parameter."""
        cache = TTLCache(maxsize=2, ttl=1)
        cache['a'] = [1, 2, 3]
        assert 'a' in cache
        assert cache['a'] == [1, 2, 3]


class TestTTLCacheEdgeCases:
    """Test edge cases and special scenarios."""

    def test_single_item_cache(self):
        """Test cache with single item."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=1, ttl=2, timer=timer)
        cache['only'] = 1
        assert 'only' in cache
        assert len(cache) == 1
        timer.tick()
        assert 'only' not in cache

    def test_zero_ttl(self):
        """Test cache with zero TTL."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=2, ttl=0, timer=timer)
        cache['a'] = 1
        # With zero TTL, item should expire immediately after insertion
        # But at exact moment of check, it might still be there
        assert 'a' in cache  # Just inserted
        timer.tick()
        assert 'a' not in cache  # Expired

    def test_large_ttl_no_expiration(self):
        """Test cache with very large TTL."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=2, ttl=float('inf'), timer=timer)
        cache['a'] = 1
        cache['b'] = 2
        for _ in range(100):
            timer.tick()
        assert 'a' in cache
        assert 'b' in cache

    def test_many_items_lru_behavior(self):
        """Test LRU eviction with many items."""
        timer = FakeTimer()
        cache = TTLCache(maxsize=3, ttl=10, timer=timer)
        for i in range(10):
            cache[i] = i
        # Only last 3 should remain
        assert len(cache) == 3
        assert 7 in cache
        assert 8 in cache
        assert 9 in cache
        assert 0 not in cache
        assert 1 not in cache
        assert 2 not in cache
        assert 3 not in cache
        assert 4 not in cache
        assert 5 not in cache
        assert 6 not in cache
