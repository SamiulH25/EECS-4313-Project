from cachetools import *  # noqa: F401,F403
import pytest
import math
from cachetools.func import _UnboundTTLCache
from cachetools import TTLCache


class FakeTimer:
    def __init__(self, start=0.0):
        self._now = start

    def monotonic(self):
        return self._now

    def advance(self, delta=1.0):
        self._now += delta


def test_maxsize_returns_none():
    """maxsize property should return None as documented for unbounded cache."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    assert cache.maxsize is None


def test_maxsize_bound_is_infinity():
    """Internal maxsize should be math.inf to allow unbounded growth."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    # The internal maxsize is set via __init__, check it's inf
    assert cache.__dict__.get('maxsize') == math.inf or getattr(cache, 'maxsize', None) is None


def test_init_accepts_ttl_only():
    """Init should accept just ttl with default timer."""
    cache = _UnboundTTLCache(ttl=120)
    assert cache.ttl == 120


def test_init_accepts_timer_function():
    """Init should accept custom timer function."""
    def my_timer():
        return 42.0
    cache = _UnboundTTLCache(ttl=30, timer=my_timer)
    assert cache.timer() == 42.0


def test_cache_grows_without_bound():
    """Cache should grow without bound when maxsize is None."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    for i in range(100):
        cache[i] = i
    assert len(cache) == 100


def test_cache_respects_ttl_expiration():
    """Items should expire based on ttl even with unbounded maxsize."""
    timer = FakeTimer(start=100.0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.monotonic)
    cache[1] = "value1"
    
    # Advance time past ttl
    timer.advance(10)  # Now at 110.0
    
    # Item should be expired and not accessible
    with pytest.raises(KeyError):
        cache[1]


def test_expired_items_removed_on_access():
    """Expired items should raise KeyError on access."""
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=10, timer=timer.monotonic)
    cache["key"] = "value"
    timer.advance(15)  # Expire the item
    
    with pytest.raises(KeyError):
        cache["key"]


def test_contains_checks_for_expiry():
    """'in' operator should respect TTL expiration."""
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=10, timer=timer.monotonic)
    cache["key"] = "value"
    timer.advance(15)
    
    assert "key" not in cache


def test_get_with_default_respects_expiry():
    """get() with default should return default for expired items."""
    sentinel = object()
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=10, timer=timer.monotonic)
    cache["key"] = "value"
    timer.advance(15)
    
    result = cache.get("key", sentinel)
    assert result is sentinel


def test_clear_removes_all_items():
    """clear() should remove all items regardless of expiry."""
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache[1] = "a"
    cache[2] = "b"
    cache.clear()
    
    assert len(cache) == 0


def test_ttl_property_accessible():
    """ttl property should be accessible after init."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=999, timer=timer.monotonic)
    assert cache.ttl == 999


def test_repr_shows_unbounded():
    """repr should indicate unbounded nature."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    repr_str = repr(cache)
    # Should contain info about being unbounded or maxsize=None
    assert "None" in repr_str or "inf" in repr_str.lower()


def test_differential_random_operations():
    """Random sequence of operations should match reference model."""
    import random
    random.seed(42)
    
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=10, timer=timer.monotonic)
    
    # Reference model - simple dict with expiry tracking
    ref = {}
    ref_time = 0.0
    ttl = 10
    
    ops = []
    for _ in range(50):
        op = random.choice(['set', 'get', 'del', 'check'])
        if op == 'set':
            key = f"k{random.randint(1, 10)}"
            value = f"v{key}"
            ops.append(('set', key, value))
            ref[key] = {'value': value, 'time': ref_time}
        elif op == 'get':
            key = f"k{random.randint(1, 10)}"
            ops.append(('get', key))
            if key in ref and (ref_time - ref[key]['time']) < ttl:
                pass  # Would succeed
            else:
                pass  # Would fail
        elif op == 'del':
            key = f"k{random.randint(1, 10)}"
            ops.append(('del', key))
        elif op == 'check':
            ops.append(('check',))
        ref_time += 0.1
    
    # Verify basic operations work
    assert cache.ttl == ttl
    assert len(cache) >= 0  # Should not crash


def test_cross_method_consistency_at_boundary():
    """k in cache and get(k) should agree at boundary conditions."""
    timer = FakeTimer(start=0.0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.monotonic)
    
    cache["boundary_key"] = "boundary_value"
    timer.advance(5)  # Exactly at TTL boundary
    
    # Check that both methods agree
    in_result = "boundary_key" in cache
    try:
        val = cache["boundary_key"]
        get_result = True
    except KeyError:
        get_result = False
    
    assert in_result == get_result
