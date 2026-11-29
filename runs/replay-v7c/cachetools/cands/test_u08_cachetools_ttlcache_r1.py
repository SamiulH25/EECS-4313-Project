"""Pytest tests for TTLCache boundary conditions and consistency."""
from cachetools import *  # noqa: F401,F403
import math
from cachetools import TTLCache
from hypothesis import given, settings, strategies as st
import pytest


class FakeTimer:
    """Fake timer that returns a fixed time value."""
    def __init__(self, start_time=0):
        self.time = start_time

    def __call__(self):
        return self.time


class AutoTickTimer:
    """Timer that auto-increments on each call."""
    def __init__(self, start_time=0):
        self.time = start_time
        self.auto = True

    def __call__(self):
        self.time += 1
        return self.time


class TestTTLCacheBoundary:
    """Test TTLCache boundary conditions and cross-method consistency."""

    @pytest.fixture
    def cache_with_timer(self):
        """Create a TTLCache with a controllable timer."""
        return TTLCache(maxsize=10, ttl=2, timer=FakeTimer(start_time=0))

    def test_contains_at_expiration_boundary_equal(self, cache_with_timer):
        """Test that item at exact expiration is NOT considered expired (<= boundary)."""
        cache = cache_with_timer
        cache['a'] = 1
        # At time 2, expires = 0 + 2 = 2. timer() = 2. 2 <= 2 should be True, so not expired
        assert cache.timer() == 2
        assert 'a' in cache  # Should still be accessible at exact expiry
        
    def test_contains_after_expiration_just_over(self, cache_with_timer):
        """Test that item just after expiration IS considered expired."""
        cache = cache_with_timer
        cache['b'] = 2
        # Advance timer past expiry: expires = 2, timer = 3
        cache.timer.time = 3
        assert 'b' not in cache  # Should be expired now
        
    def test_getitem_at_expiration_boundary_agrees_with_contains(self, cache_with_timer):
        """Cross-method: getitem at exact expiry should succeed if contains says yes."""
        cache = cache_with_timer
        cache['x'] = 100
        # Exact boundary: timer = 2, expires = 2
        assert cache.timer() == 2
        try:
            val = cache['x']
            reachable = True
        except KeyError:
            reachable = False
        assert ('x' in cache) == reachable
        
    def test_getitem_after_expiration_raises_keyerror(self, cache_with_timer):
        """getitem should raise KeyError when item is expired."""
        cache = cache_with_timer
        cache['y'] = 200
        cache.timer.time = 3  # Past expiry
        with pytest.raises(KeyError):
            cache['y']
            
    def test_setitem_sets_correct_expiry_time(self, cache_with_timer):
        """Test that setitem sets expiry to current_time + ttl exactly."""
        cache = cache_with_timer
        cache.timer.time = 5
        cache['z'] = 300
        link = cache._TTLCache__links['z']
        expected = 5 + 2  # timer + ttl
        assert link.expires == expected
        
    def test_iter_at_expiration_boundary_includes_item(self, cache_with_timer):
        """Items at exact expiry should be included in iteration."""
        cache = cache_with_timer
        cache['i1'] = 1
        cache['i2'] = 2
        # At exact boundary, both items should be present
        assert list(cache) == ['i1', 'i2']
        
    def test_expire_removes_exact_boundary_items(self, cache_with_timer):
        """expire() should remove items that are strictly older than time."""
        cache = cache_with_timer
        cache['e1'] = 1
        cache['e2'] = 2
        # e1 expires at 2, e2 expires at 4
        # When time = 2, e1 is at boundary (not expired), e2 is fresh
        expired = cache.expire(2)
        assert len(expired) == 0
        assert len(cache) == 2
        
    def test_expire_removes_past_boundary_items(self, cache_with_timer):
        """expire() should remove items that are strictly past their expiry."""
        cache = cache_with_timer
        cache['p1'] = 1
        cache['p2'] = 2
        # p1 expires at 2, p2 expires at 4
        # When time = 3, p1 is expired, p2 is not
        expired = cache.expire(3)
        assert len(expired) == 1
        assert expired[0][0] == 'p1'
        assert len(cache) == 1
        
    def test_delitem_on_expired_raises_keyerror(self, cache_with_timer):
        """delitem should raise KeyError on expired items."""
        cache = cache_with_timer
        cache['d1'] = 1
        cache.timer.time = 3  # Expired
        with pytest.raises(KeyError):
            del cache['d1']
            
    def test_popitem_skips_expired_and_returns_lru(self, cache_with_timer):
        """popitem should skip expired items and return LRU non-expired item."""
        cache = cache_with_timer
        cache['l1'] = 1  # expires at 2
        cache['l2'] = 2  # expires at 4
        cache['l3'] = 3  # expires at 6
        cache.timer.time = 3  # l1 is expired
        key, val = cache.popitem()
        assert key == 'l2'  # l1 skipped as expired, l2 is LRU of remaining
        assert val == 2


class TestTTLCacheHypothesis:
    """Property-based tests using hypothesis."""

    @given(st.integers(min_value=-5, max_value=10),
           st.integers(min_value=1, max_value=10),
           st.integers(min_value=0, max_value=20))
    @settings(max_examples=50)
    def test_contains_getitem_consistency(self, key, ttl, start_time):
        """Test that contains and getitem agree on all cases."""
        timer = FakeTimer(start_time=start_time)
        cache = TTLCache(maxsize=10, ttl=ttl, timer=timer)
        cache[key] = "value"
        
        # Check at various time points relative to expiry
        for offset in [-1, 0, 1, 2]:
            timer.time = start_time + ttl + offset
            contains_result = key in cache
            try:
                cache[key]
                getitem_reachable = True
            except KeyError:
                getitem_reachable = False
            assert contains_result == getitem_reachable, \
                f"Mismatch at offset {offset}: contains={contains_result}, getitem={getitem_reachable}"

    @given(st.lists(st.integers(min_value=0, max_value=100), max_size=20))
    @settings(max_examples=50)
    def test_iter_consistency_with_len(self, keys):
        """Test that len() and iter() are consistent."""
        timer = FakeTimer(start_time=0)
        cache = TTLCache(maxsize=100, ttl=math.inf, timer=timer)
        
        for k in keys:
            cache[k] = k * 2
            
        length = len(cache)
        items = list(cache)
        assert len(items) == length, "len() and iter() count mismatch"
        assert len(set(items)) == length, "iter() has duplicates"

    @given(st.integers(min_value=1, max_value=5),
           st.integers(min_value=1, max_value=10),
           st.integers(min_value=0, max_value=20))
    @settings(max_examples=50)
    def test_expire_boundary_conditions(self, num_items, ttl, start_time):
        """Test expire behavior at various boundaries."""
        timer = FakeTimer(start_time=start_time)
        cache = TTLCache(maxsize=num_items, ttl=ttl, timer=timer)
        
        # Fill cache
        for i in range(num_items):
            cache[i] = i
            
        # Test at exact boundary
        timer.time = start_time + ttl
        expired = cache.expire(timer.time)
        assert len(expired) == 0, "Items at exact boundary should not be expired"
        
        # Test just past boundary
        timer.time = start_time + ttl + 1
        expired = cache.expire(timer.time)
        assert len(expired) == num_items, "All items should be expired just past boundary"

    @given(st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=10))
    @settings(max_examples=30)
    def test_setitem_expiry_calculation(self, keys):
        """Test that setitem calculates correct expiry times."""
        timer = FakeTimer(start_time=100)
        cache = TTLCache(maxsize=100, ttl=5, timer=timer)
        
        for k in keys:
            cache[k] = k * 10
            
        for k in keys:
            link = cache._TTLCache__links[k]
            expected_expiry = timer.time + 5
            assert link.expires == expected_expiry, \
                f"Expected expiry {expected_expiry} for key {k}, got {link.expires}"

    @given(st.integers(min_value=0, max_value=20),
           st.integers(min_value=1, max_value=10))
    @settings(max_examples=30)
    def test_maxsize_and_ttl_interaction(self, maxsize, ttl):
        """Test interaction between maxsize and TTL."""
        timer = FakeTimer(start_time=0)
        cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
        
        # Add more items than maxsize
        for i in range(maxsize + 5):
            cache[i] = i
            
        # All added items should have valid expiry times
        for i in range(maxsize, maxsize + 5):
            link = cache._TTLCache__links.get(i)
            if link is not None:
                assert link.expires == timer.time + ttl, \
                    f"Item {i} has wrong expiry time"
                
    @given(st.integers(min_value=0, max_value=100))
    @settings(max_examples=20)
    def test_default_timer_monotonic(self, seed):
        """Test that default timer behaves monotonically."""
        from datetime import timedelta
        cache = TTLCache(maxsize=10, ttl=1, timer=lambda: timedelta(seconds=seed))
        
        t1 = cache.timer()
        t2 = cache.timer()
        assert t1 <= t2, "Timer should be monotonic"


class TestTTLCacheDefaults:
    """Test default argument behavior."""

    def test_default_timer_is_monotonic(self):
        """Default timer should work without issues."""
        cache = TTLCache(maxsize=5, ttl=1)
        t1 = cache.timer()
        t2 = cache.timer()
        assert isinstance(t1, float)
        assert t1 <= t2
        
    def test_default_getsizeof_works(self):
        """Default getsizeof should work."""
        cache = TTLCache(maxsize=5, ttl=1)
        cache['key'] = 'value'
        assert cache.currsize() > 0
        
    def test_explicit_defaults_match_omitted(self):
        """Explicit defaults should match omitted arguments."""
        cache1 = TTLCache(maxsize=10, ttl=2)
        cache2 = TTLCache(maxsize=10, ttl=2, timer=lambda: 0)
        
        cache1['a'] = 1
        cache2['a'] = 1
        
        assert cache1['a'] == cache2['a']
        assert cache1.ttl == cache2.ttl
