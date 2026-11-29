from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import _TimedCache, TTLCache
from unittest.mock import MagicMock


class FakeTimer:
    """A fake timer that tracks calls and allows us to control time."""
    def __init__(self):
        self._time = 0.0
    
    def advance(self, amount):
        self._time += amount
    
    def __enter__(self):
        return self._time
    
    def __exit__(self, *args):
        pass


def test_init_with_default_timer():
    cache = _TimedCache(maxsize=5)
    assert cache.maxsize == 5
    assert callable(cache.timer)


def test_init_with_custom_timer():
    fake_timer = MagicMock()
    cache = _TimedCache(maxsize=10, timer=fake_timer)
    assert cache.maxsize == 10
    assert cache.timer is fake_timer


def test_repr_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    fake_time = cache.timer()
    fake_time.advance(100)  # Advance time past expiration
    
    with cache.timer() as t:
        cache.expire(t)
    
    repr_str = repr(cache)
    assert "1" not in repr_str or "expired" in repr_str.lower()


def test_len_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    cache[2] = "two"
    
    fake_time = cache.timer()
    fake_time.advance(100)
    
    with cache.timer() as t:
        cache.expire(t)
    
    assert len(cache) <= 1


def test_currsize_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    cache[2] = "two"
    
    fake_time = cache.timer()
    fake_time.advance(100)
    
    with cache.timer() as t:
        cache.expire(t)
    
    assert cache.currsize <= 1


def test_clear_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    cache[2] = "two"
    
    fake_time = cache.timer()
    fake_time.advance(100)
    
    with cache.timer() as t:
        cache.expire(t)
        cache.clear()
    
    assert len(cache) == 0


def test_get_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    cache[2] = "two"
    
    fake_time = cache.timer()
    fake_time.advance(100)
    
    with cache.timer() as t:
        cache.expire(t)
    
    assert cache.get(1) is None
    assert cache.get(2) is None


def test_pop_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    cache[2] = "two"
    
    fake_time = cache.timer()
    fake_time.advance(100)
    
    with cache.timer() as t:
        cache.expire(t)
    
    result = cache.pop(1, None)
    assert result is None


def test_setdefault_expires_items():
    cache = _TimedCache(maxsize=2, timer=FakeTimer())
    cache[1] = "one"
    cache[2] = "two"
    
    fake_time = cache.timer()
    fake_time.advance(100)
    
    with cache.timer() as t:
        cache.expire(t)
    
    assert cache.setdefault(1, "default") is None
    assert cache.setdefault(3, "new") == "new"


@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_differential_timedcache_vs_dict(keys):
    """Compare _TimedCache behavior against a reference dict implementation."""
    ref = {}
    timed_cache = _TimedCache(maxsize=100, timer=lambda: 0.0)
    
    for k, v in zip(keys, keys):
        ref[k] = v
        timed_cache[k] = v
    
    for k in keys:
        if k in ref:
            assert timed_cache.get(k) == ref[k]
            assert k in timed_cache
        else:
            assert timed_cache.get(k, None) is None
            assert k not in timed_cache


@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_ttlcache_expiry_boundary(ttu_values):
    """Test TTLCache expiry at exact boundary - items should expire when ttl passes exactly."""
    from datetime import timedelta
    
    class FakeTTLTimer:
        def __init__(self):
            self._time = 0.0
        
        def advance(self, amount):
            self._time += amount
        
        def __enter__(self):
            return self._time
        
        def __exit__(self, *args):
            pass
    
    fake_timer = FakeTTLTimer()
    cache = TTLCache(maxsize=10, ttl=timedelta(seconds=1), timer=fake_timer)
    
    key = "test_key"
    value = "test_value"
    cache[key] = value
    
    # At time 0, item should be present
    assert key in cache
    assert cache.get(key) == value
    
    # Advance time by exactly 1 second (the ttl)
    fake_timer.advance(1)
    
    # Item should still be accessible (expires AT the boundary, not before)
    # But we need to check what the docs say about boundary behavior
    # The docs don't specify, so we test consistency
    try:
        _ = cache[key]
        reachable = True
    except KeyError:
        reachable = False
    
    in_cache = key in cache
    
    # These should agree
    assert reachable == in_cache


def test_timer_property_returns_callable():
    """Test that timer property returns the timer function."""
    fake_timer = MagicMock(return_value=123.456)
    cache = _TimedCache(maxsize=5, timer=fake_timer)
    
    assert cache.timer is fake_timer


def test_maxsize_validation():
    """Test that maxsize can be set to various values."""
    cache = _TimedCache(maxsize=0)
    assert cache.maxsize == 0
    
    cache = _TimedCache(maxsize=1)
    assert cache.maxsize == 1
    
    cache = _TimedCache(maxsize=1000)
    assert cache.maxsize == 1000


def test_empty_cache_operations():
    """Test operations on an empty cache."""
    cache = _TimedCache(maxsize=5, timer=lambda: 0.0)
    
    assert len(cache) == 0
    assert cache.currsize == 0
    assert cache.get("nonexistent", "default") == "default"
    assert cache.pop("nonexistent", None) is None
    assert cache.setdefault("new", "value") == "value"
    assert "new" in cache
    assert cache["new"] == "value"
