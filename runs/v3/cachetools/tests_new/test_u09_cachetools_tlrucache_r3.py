from cachetools import *
import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, initial=0):
        self._time = initial
        self._lock = False

    def __call__(self):
        return self._time

    @property
    def time(self):
        return self._time

    def tick(self):
        self._time += 1

    def reset(self, value=0):
        self._time = value

class TimerBasedTest:

    @pytest.fixture
    def timer(self):
        return FakeTimer()

    @pytest.fixture
    def cache_with_timer(self, timer):
        return TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10, timer=timer)

def test_contains_at_exact_expiry_boundary_includes_item():
    """__contains__ should include items at exact expiry boundary (L538 uses < which excludes equals)."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 2, timer=timer)
    cache[1] = 'a'
    assert 1 in cache
    timer.tick()
    assert 1 in cache
    timer.tick()
    assert 1 in cache, f'At t={timer.time}, contains failed'

def test_expire_with_none_uses_current_timer_value():
    """expire(None) should use current timer value, not raise or ignore (L594)."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 1, timer=timer)
    cache[1] = 'a'
    cache[2] = 'b'
    timer.tick()
    result = cache.expire(None)
    assert len(cache) == 0

def test_ttl_cache_expiration_consistency_with_reference():
    """Test expiration behavior matches expected TTL semantics."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    for i in range(5):
        cache[i] = i
    assert len(cache) == 5
    timer.tick()
    timer.tick()
    timer.tick()
    timer.tick()
    timer.tick()
    remaining = [k for k in range(5) if k in cache]
    assert len(remaining) > 0, 'Items at exact expiry should still be accessible'

def test_expire_removes_only_genuinely_expired_items():
    """expire should only remove items whose TTL has truly passed."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 3, timer=timer)
    cache[1] = 'a'
    cache[2] = 'b'
    cache[3] = 'c'
    timer.tick()
    timer.tick()
    result = cache.expire(None)
    assert len(result) == 0, f'No items should be expired at t=2, but got {result}'
    assert len(cache) == 3
