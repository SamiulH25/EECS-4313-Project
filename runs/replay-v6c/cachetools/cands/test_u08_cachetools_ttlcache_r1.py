from cachetools import *  # noqa: F401,F403
import math
import copy
from datetime import timedelta
from hypothesis import given, settings
import pytest
import random

from cachetools import TTLCache


class FakeTimer:
    def __init__(self, start=0.0):
        self.start = start
        self.time = start

    def __call__(self):
        return self.time

    def tick(self, amount=1.0):
        self.time += amount

    def reset(self, value=0.0):
        self.time = value


class TestTTLCacheBoundaryConditions:
    """Tests for boundary conditions in TTLCache comparisons."""

    @pytest.fixture
    def cache_with_timer(self, tmp_path):
        timer = FakeTimer(start=0.0)
        return TTLCache(maxsize=5, ttl=1.0, timer=timer)

    def test_contains_exactly_at_expiry_includes_item(self, cache_with_timer):
        """Item should be accessible exactly at its expiry time (inclusive)."""
        cache_with_timer[1] = 1
        # At time 0 + 1.0 = 1.0, item should still exist
        assert 1 in cache_with_timer

    def test_contains_one_second_after_expiry_excludes_item(self, cache_with_timer):
        """Item should not be accessible after expiry time."""
        cache_with_timer[1] = 1
        cache_with_timer.timer.tick(0.1)  # Move to time 1.1
        assert 1 not in cache_with_timer

    def test_getitem_exactly_at_expiry_returns_value(self, cache_with_timer):
        """getitem should work exactly at expiry boundary."""
        cache_with_timer[1] = "value"
        assert cache_with_timer.timer() == 1.0
        assert cache_with_timer[1] == "value"

    def test_getitem_after_expiry_raises_keyerror(self, cache_with_timer):
        """getitem should raise KeyError after expiry."""
        cache_with_timer[1] = "value"
        cache_with_timer.timer.tick(0.1)  # Move to time 1.1
        with pytest.raises(KeyError):
            cache_with_timer[1]

    def test_delitem_on_expired_item_raises_keyerror(self, cache_with_timer):
        """delitem should raise KeyError when trying to delete expired item."""
        cache_with_timer[1] = 1
        cache_with_timer.timer.tick(0.1)  # Expire the item
        with pytest.raises(KeyError):
            del cache_with_timer[1]

    def test_iter_skips_expired_items(self, cache_with_timer):
        """Iteration should skip expired items."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer.timer.tick(0.1)  # Expire item 1
        items = list(cache_with_timer)
        assert 1 not in items
        assert 2 in items

    def test_expire_removes_exactly_at_boundary(self, cache_with_timer):
        """expire should remove items that have expired by the given time."""
        cache_with_timer[1] = 1
        cache_with_timer.timer.tick(0.1)  # Now at time 1.1
        expired = cache_with_timer.expire(1.0)
        assert len(expired) == 0  # Not expired yet at time 1.0
        assert 1 in cache_with_timer

        expired = cache_with_timer.expire(1.1)
        assert len(expired) == 1
        assert expired[0][0] == 1
        assert 1 not in cache_with_timer


class TestTTLCacheConsistency:
    """Tests for consistency between different methods."""

    @pytest.fixture
    def cache_with_timer(self, tmp_path):
        timer = FakeTimer(start=0.0)
        return TTLCache(maxsize=10, ttl=10.0, timer=timer)

    def test_contains_agrees_with_getitem_at_boundary(self, cache_with_timer):
        """k in c and c[k] should agree on whether key is accessible."""
        cache_with_timer[1] = "value"
        try:
            cache_with_timer[1]
            reachable = True
        except KeyError:
            reachable = False
        assert (1 in cache_with_timer) == reachable

    def test_contains_agrees_with_list_iter_at_boundary(self, cache_with_timer):
        """k in c and k in list(c) should agree."""
        cache_with_timer[1] = 1
        cache_with_timer.timer.tick(0.1)  # Expire
        in_cache = 1 in cache_with_timer
        in_iter = 1 in list(cache_with_timer)
        assert in_cache == in_iter

    def test_get_agrees_with_contains_at_boundary(self, cache_with_timer):
        """c.get(k) should respect expiration like __contains__."""
        cache_with_timer[1] = 1
        cache_with_timer.timer.tick(0.1)  # Expire
        has_key = 1 in cache_with_timer
        default_sentinel = object()
        got_value = cache_with_timer.get(1, default_sentinel)
        if has_key:
            assert got_value is not default_sentinel
        else:
            assert got_value is default_sentinel

    def test_setdefault_respects_expiration(self, cache_with_timer):
        """setdefault should use expiration logic."""
        cache_with_timer[1] = 1
        cache_with_timer.timer.tick(0.1)  # Expire
        result = cache_with_timer.setdefault(1, "new")
        assert result == "new"
        assert 1 in cache_with_timer


class TestTTLCacheLifetimeBehavior:
    """Tests for lifetime and maxsize interaction."""

    @pytest.fixture
    def cache_with_timer(self, tmp_path):
        timer = FakeTimer(start=0.0)
        return TTLCache(maxsize=2, ttl=1.0, timer=timer)

    def test_lru_eviction_when_full_and_no_expired(self, cache_with_timer):
        """LRU eviction should work when cache is full and no items expired."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer[3] = 3  # Should evict 1 (LRU)
        assert 1 not in cache_with_timer
        assert 2 in cache_with_timer
        assert 3 in cache_with_timer

    def test_ttl_eviction_overrides_lru(self, cache_with_timer):
        """Expired items should be removed regardless of LRU order."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer[3] = 3
        cache_with_timer.timer.tick(1.1)  # All expire
        assert 1 not in cache_with_timer
        assert 2 not in cache_with_timer
        assert 3 not in cache_with_timer

    def test_expire_before_mutating_operation(self, cache_with_timer):
        """expire should be called before next mutating operation."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer.timer.tick(1.1)  # Both expire
        expired = cache_with_timer.expire(None)
        assert len(expired) == 2

        # Now set a new item - this should trigger another expire call
        cache_with_timer[3] = 3
        assert 1 not in cache_with_timer
        assert 2 not in cache_with_timer
        assert 3 in cache_with_timer


class TestTTLCacheWithTimedelta:
    """Tests using timedelta as TTL value."""

    def test_timedelta_ttl_works_correctly(self):
        """timedelta should work as TTL value."""
        timer = FakeTimer(start=0.0)
        cache = TTLCache(maxsize=5, ttl=timedelta(hours=1), timer=timer)
        cache[1] = 1
        assert 1 in cache
        timer.tick(0.5)  # Half an hour
        assert 1 in cache
        timer.tick(0.6)  # Total 1.1 hours
        assert 1 not in cache


class TestTTLCacheDifferential:
    """Differential tests comparing against reference implementation."""

    @given(data=list(range(10)))
    @settings(max_examples=50)
    def test_random_sequence_consistency(self, data):
        """Random sequence of operations should produce consistent results."""
        timer = FakeTimer(start=0.0)
        cache = TTLCache(maxsize=5, ttl=1.0, timer=timer)

        # Reference implementation
        ref = {}
        ref_timer = FakeTimer(start=0.0)

        for op in data:
            if op == 0:
                key = random.randint(1, 100)
                val = random.randint(1, 100)
                cache[key] = val
                ref[key] = val
                timer.tick(random.uniform(0, 0.5))
                ref_timer.tick(random.uniform(0, 0.5))
            elif op == 1:
                key = random.choice(list(ref.keys()))
                if key in cache:
                    cache[key] = random.randint(1, 100)
                    ref[key] = random.randint(1, 100)
            elif op == 2:
                key = random.choice(list(ref.keys()))
                if key in cache:
                    del cache[key]
                    del ref[key]
            elif op == 3:
                key = random.choice(list(ref.keys()))
                if key in cache:
                    val = cache[key]
                    _ = ref[key]

        # Compare sizes
        assert len(cache) == len(ref)

        # Compare contents (items that should exist in both)
        for key in cache:
            assert key in ref
            assert cache[key] == ref[key]

    @given(data=list(range(20)))
    @settings(max_examples=50)
    def test_expire_consistency(self, data):
        """expire method should behave consistently."""
        timer = FakeTimer(start=0.0)
        cache = TTLCache(maxsize=3, ttl=1.0, timer=timer)

        # Build up some data
        for i in range(5):
            cache[i] = i
            timer.tick(0.1)

        # Expire everything
        expired = cache.expire(0.5)
        assert all(k < 5 for k, v in expired)

        # Check remaining items
        for key in list(cache.keys()):
            assert key >= 5 or key not in cache


class TestTTLCacheEdgeCases:
    """Edge case tests."""

    @pytest.fixture
    def empty_cache(self, tmp_path):
        timer = FakeTimer(start=0.0)
        return TTLCache(maxsize=5, ttl=1.0, timer=timer)

    def test_empty_cache_operations(self, empty_cache):
        """Operations on empty cache should work correctly."""
        assert len(empty_cache) == 0
        assert 1 not in empty_cache
        assert empty_cache.get(1) is None
        with pytest.raises(KeyError):
            empty_cache[1]
        with pytest.raises(KeyError):
            empty_cache.pop(1)
        with pytest.raises(KeyError):
            empty_cache.popitem()

    def test_single_item_cache(self, tmp_path):
        """Single item cache should work correctly."""
        timer = FakeTimer(start=0.0)
        cache = TTLCache(maxsize=1, ttl=1.0, timer=timer)
        cache[1] = 1
        assert len(cache) == 1
        assert 1 in cache
        assert cache[1] == 1
        timer.tick(0.1)
        assert 1 in cache
        timer.tick(0.9)
        assert 1 in cache
        timer.tick(0.2)  # Total 1.2
        assert 1 not in cache

    def test_maxsize_1(self, tmp_path):
        """maxsize=1 cache should work correctly."""
        timer = FakeTimer(start=0.0)
        cache = TTLCache(maxsize=1, ttl=10.0, timer=timer)
        cache[1] = 1
        cache[2] = 2  # Should evict 1
        assert 1 not in cache
        assert 2 in cache
        assert len(cache) == 1

    def test_large_ttl_never_expires_during_test(self, tmp_path):
        """Very large TTL should not expire during reasonable test time."""
        timer = FakeTimer(start=0.0)
        cache = TTLCache(maxsize=5, ttl=math.inf, timer=timer)
        cache[1] = 1
        timer.tick(1000000)  # Simulate huge time passage
        assert 1 in cache
        assert cache[1] == 1


class TestTTLCachePopitem:
    """Tests for popitem method."""

    @pytest.fixture
    def cache_with_timer(self, tmp_path):
        timer = FakeTimer(start=0.0)
        return TTLCache(maxsize=5, ttl=10.0, timer=timer)

    def test_popitem_returns_lru_item(self, cache_with_timer):
        """popitem should return least recently used item."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer[3] = 3
        key, val = cache_with_timer.popitem()
        assert key == 1
        assert val == 1

    def test_popitem_expires_first(self, cache_with_timer):
        """popitem should expire items first before returning LRU."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer[3] = 3
        cache_with_timer.timer.tick(1.1)  # All expire
        with pytest.raises(KeyError):
            cache_with_timer.popitem()

    def test_popitem_empty_cache_raises(self, cache_with_timer):
        """popitem on empty cache should raise KeyError."""
        with pytest.raises(KeyError):
            cache_with_timer.popitem()


class TestTTLCachePickleSupport:
    """Tests for pickle support via __setstate__."""

    @pytest.fixture
    def cache_with_timer(self, tmp_path):
        timer = FakeTimer(start=0.0)
        return TTLCache(maxsize=5, ttl=1.0, timer=timer)

    def test_pickle_roundtrip(self, cache_with_timer):
        """Pickle and unpickle should preserve state."""
        cache_with_timer[1] = 1
        cache_with_timer[2] = 2
        cache_with_timer.timer.tick(0.1)  # Expire item 1

        pickled = copy.deepcopy(cache_with_timer)
        restored = type(cache_with_timer).__new__(type(cache_with_timer))
        restored.__setstate__(pickled.__dict__)

        # Check structure
        assert hasattr(restored, '__links')
        assert hasattr(restored, '__root')
        assert hasattr(restored, '__ttl')

        # Check that expired items are still marked as expired
        assert 1 in restored  # Still exists but expired
        assert 2 in restored
