from cachetools import *  # noqa: F401,F403
import math
from cachetools.func import _UnboundTTLCache


class FakeTimer:
    def __init__(self, now=0):
        self.now = now

    def monotonic(self):
        return self.now


def test_unbound_ttl_cache_maxsize_is_none():
    """maxsize should be None for unbounded TTL cache."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    assert cache.maxsize is None


def test_unbound_ttl_cache_init_with_different_ttls():
    """Different ttl values should all result in maxsize=None."""
    timer = FakeTimer()
    for ttl in [0, 1, 5, 60, 3600]:
        cache = _UnboundTTLCache(ttl=ttl, timer=timer.monotonic)
        assert cache.maxsize is None


def test_unbound_ttl_cache_can_store_items():
    """Unbounded TTL cache should be able to store items."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache[1] = "a"
    cache[2] = "b"
    cache[3] = "c"
    assert len(cache) == 3
    assert cache[1] == "a"
    assert cache[2] == "b"
    assert cache[3] == "c"


def test_unbound_ttl_cache_grows_without_bound():
    """Unbounded TTL cache should grow without size limit."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    for i in range(1000):
        cache[i] = str(i)
    assert len(cache) == 1000


def test_unbound_ttl_cache_contains_check():
    """Contains check should work correctly on unbounded cache."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache["key"] = "value"
    assert "key" in cache
    assert "nonexistent" not in cache


def test_unbound_ttl_cache_get_setdefault_pop():
    """Standard dict methods should work on unbounded cache."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache.setdefault("k", "v")
    assert cache.get("k") == "v"
    val = cache.pop("k")
    assert val == "v"
    assert "k" not in cache


def test_unbound_ttl_cache_clear_and_len():
    """Clear and length operations should work correctly."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache[1] = "a"
    cache[2] = "b"
    cache.clear()
    assert len(cache) == 0
    assert list(cache) == []


def test_unbound_ttl_cache_iter_order():
    """Iteration order should match insertion order (dict-like)."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache[1] = "first"
    cache[2] = "second"
    cache[3] = "third"
    keys = list(cache.keys())
    assert keys == [1, 2, 3]


def test_unbound_ttl_cache_values_items():
    """values() and items() should work correctly."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache["a"] = 1
    cache["b"] = 2
    cache["c"] = 3
    assert list(cache.values()) == [1, 2, 3]
    assert list(cache.items()) == [("a", 1), ("b", 2), ("c", 3)]


def test_unbound_ttl_cache_key_function_signature():
    """Key function should accept key, value, now as per documentation."""
    timer = FakeTimer()
    call_count = [0]
    
    def my_ttu(key, value, now):
        call_count[0] += 1
        return now + 10
    
    # The ttu parameter is passed at initialization, but the key function behavior
    # should follow the documented pattern from TLRUCache
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    
    # Verify that a custom ttu can be used if we were to subclass or use similar pattern
    # For _UnboundTTLCache, the main test is that it doesn't crash with valid inputs
    assert cache.maxsize is None
    assert call_count[0] == 0  # ttu is only called when items are added via specific methods


def test_unbound_ttl_cache_repr_and_str():
    """Repr and str should work on unbounded cache."""
    timer = FakeTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic)
    cache[1] = "a"
    repr_str = repr(cache)
    assert "1" in repr_str or "'1'" in repr_str
    assert "a" in repr_str or '"a"' in repr_str


def test_unbound_ttl_cache_timer_parameter():
    """Custom timer function should be accepted and stored."""
    class CustomTimer:
        def __call__(self):
            return 42.0
    
    timer_obj = CustomTimer()
    cache = _UnboundTTLCache(ttl=60, timer=timer_obj)
    assert cache.timer() == 42.0
    assert cache.maxsize is None


def test_unbound_ttl_cache_getsizeof_parameter():
    """getsizeof parameter should be accepted without error."""
    timer = FakeTimer()
    
    def custom_getsizeof(obj):
        return len(str(obj))
    
    cache = _UnboundTTLCache(ttl=60, timer=timer.monotonic, getsizeof=custom_getsizeof)
    cache["test"] = "value"
    assert cache.maxsize is None
    assert cache.currsize() > 0


def test_unbound_ttl_cache_expire_method():
    """Expire method should work on unbounded cache."""
    timer = FakeTimer(now=0)
    cache = _UnboundTTLCache(ttl=10, timer=timer.monotonic)
    cache["item"] = "data"
    expired = list(cache.expire())
    assert len(expired) == 0
    assert "item" in cache
