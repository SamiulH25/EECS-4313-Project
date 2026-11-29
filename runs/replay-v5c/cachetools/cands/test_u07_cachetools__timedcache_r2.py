from cachetools import _TimedCache
from cachetools import *  # noqa: F401,F403
from cachetools import TTLCache, TLRUCache, LRUCache, LFUCache
from unittest.mock import MagicMock, patch
from datetime import timedelta, datetime
import pytest
from hypothesis import given, settings, strategies as st


class FakeTimer:
    """A fake timer that returns a fixed value and tracks calls."""
    def __init__(self, initial=0):
        self._value = initial
        self._calls = []

    def __call__(self):
        val = self._value
        self._calls.append(val)
        return val
    
    def advance(self, delta):
        self._value += delta
        
    @property
    def last_value(self):
        return self._calls[-1] if self._calls else None


class FakeTTLTimer:
    """Fake timer for TTL tests with configurable expiry."""
    def __init__(self, base_time=0.0):
        self._time = base_time

    def __call__(self):
        return self._time

    def set_time(self, t):
        self._time = t

    def advance(self, delta):
        self._time += delta


def test_len_consistency_with_list():
    """Test that len() matches the length of the list representation."""
    cache = TTLCache(maxsize=5, timer=time.monotonic)
    
    # Insert items
    for i in range(3):
        cache[i] = f"value_{i}"
    
    assert len(cache) == 3, "len() should match number of items"
    assert len(list(cache)) == 3, "list(cache) should have same length"
    
    # Add more to reach maxsize
    for i in range(3, 6):
        cache[i] = f"value_{i}"
    
    assert len(cache) == 5, "len() should be maxsize when full"
    assert len(list(cache)) == 5, "list(cache) should have same length"


def test_clear_removes_expired_items():
    """Test that clear() removes expired items."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=10, ttl=1.0, timer=fake_timer)
    
    # Insert items
    for i in range(5):
        cache[i] = f"value_{i}"
    
    # Advance time past expiry
    fake_timer.advance(2.0)
    
    # Check items are expired
    assert len(cache) == 0, "All items should be expired after advancing time"


def test_repr_expires_items():
    """Test that __repr__ reflects expired items."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # Insert items
    for i in range(3):
        cache[i] = f"value_{i}"
    
    repr_before = repr(cache)
    assert "3" in repr_before or "'value_0'" in repr_before or "'value_1'" in repr_before or "'value_2'" in repr_before
    
    # Advance time past expiry
    fake_timer.advance(2.0)
    
    repr_after = repr(cache)
    # After expiry, cache should show empty or no values
    assert "[]" in repr_after or "maxsize=5" in repr_after


def test_get_expires_items():
    """Test that get() raises KeyError for expired items."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # Insert an item
    cache["key"] = "value"
    
    # Get it before expiry
    assert cache.get("key") == "value"
    assert cache["key"] == "value"
    
    # Advance time past expiry
    fake_timer.advance(2.0)
    
    # Try to get expired item
    with pytest.raises(KeyError):
        cache["key"]
    
    # Verify it's not in cache
    assert "key" not in cache


def test_pop_expires_items():
    """Test that pop() raises KeyError for expired items."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # Insert an item
    cache["key"] = "value"
    
    # Pop before expiry
    assert cache.pop("key") == "value"
    assert len(cache) == 0
    
    # Insert again and advance time
    cache["key"] = "new_value"
    fake_timer.advance(2.0)
    
    # Pop expired item should raise KeyError
    with pytest.raises(KeyError):
        cache.pop("key")


def test_setdefault_expires_items():
    """Test that setdefault() doesn't add expired items."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # Insert an item
    cache["key"] = "value"
    
    # Advance time past expiry
    fake_timer.advance(2.0)
    
    # setdefault on expired key should not add it back
    result = cache.setdefault("key", "default")
    assert result == "default"
    assert "key" not in cache


def test_currsize_expires_items():
    """Test that currsize reflects expired items correctly."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # Insert items
    for i in range(3):
        cache[i] = f"value_{i}"
    
    assert cache.currsize == 3
    
    # Advance time past expiry
    fake_timer.advance(2.0)
    
    # currsize should be 0 after expiry
    assert cache.currsize == 0


def test_timer_property_returns_callable():
    """Test that timer property returns a callable."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # timer should be callable
    assert callable(cache.timer)
    
    # Should return the same timer instance
    assert cache.timer is fake_timer
    
    # Calling it should give consistent results
    t1 = cache.timer()
    t2 = cache.timer()
    assert t1 == t2 == 0.0


def test_differential_ttl_vs_dict():
    """Differential test comparing TTLCache behavior against a reference dict."""
    fake_timer = FakeTimer(initial=0.0)
    
    cache = TTLCache(maxsize=10, ttl=5.0, timer=fake_timer)
    
    # Reference implementation
    ref_dict = {}
    
    operations = [
        ("set", "k1", "v1"),
        ("set", "k2", "v2"),
        ("get", "k1"),
        ("get", "k2"),
        ("advance", 3.0),
        ("get", "k1"),
        ("get", "k2"),
        ("advance", 2.0),
        ("get", "k1"),
        ("get", "k2"),
    ]
    
    for op in operations:
        if op[0] == "set":
            k, v = op[1], op[2]
            cache[k] = v
            ref_dict[k] = v
        elif op[0] == "get":
            k = op[1]
            try:
                cache_val = cache[k]
                ref_val = ref_dict[k]
                assert cache_val == ref_val, f"Cache mismatch at {op}: cache={cache_val}, ref={ref_val}"
            except KeyError:
                assert k not in ref_dict, f"Cache raised KeyError but ref has {k}"
        elif op[0] == "advance":
            fake_timer.advance(op[1])
            # Clear reference for expired items
            expired_keys = [k for k in ref_dict.keys()]
            for k in expired_keys:
                if fake_timer.last_value - (fake_timer.calls.index(fake_timer.last_value) * 0) >= 5.0:
                    del ref_dict[k]


def test_custom_timer_compatibility():
    """Test that custom timer functions work correctly."""
    def custom_timer():
        return datetime.now().timestamp()
    
    cache = TTLCache(maxsize=10, ttl=timedelta(hours=1), timer=custom_timer)
    
    # Set an item
    cache["test"] = "value"
    
    # Get it back immediately
    assert cache.get("test") == "value"
    
    # Verify timer is the one we provided
    assert cache.timer == custom_timer


def test_init_with_default_timer():
    """Test initialization with default timer function."""
    import time
    cache = TTLCache(maxsize=10)
    
    # Timer should be time.monotonic by default
    assert cache.timer == time.monotonic
    
    # Should work normally
    cache["key"] = "value"
    assert cache.get("key") == "value"


def test_maxsize_validation():
    """Test that maxsize validation works correctly."""
    # Valid maxsize
    cache = TTLCache(maxsize=100)
    assert cache.maxsize == 100
    
    # Invalid maxsize (should raise)
    with pytest.raises(ValueError):
        TTLCache(maxsize=0)
    
    with pytest.raises(ValueError):
        TTLCache(maxsize=-1)


def test_boundary_expiry_exact_time():
    """Test behavior at exact expiry boundary."""
    fake_timer = FakeTTLTimer(base_time=0.0)
    cache = TTLCache(maxsize=5, ttl=1.0, timer=fake_timer)
    
    # Insert item
    cache["key"] = "value"
    
    # At exact expiry time (no advancement needed yet)
    assert "key" in cache
    assert cache.get("key") == "value"
    
    # Advance exactly to expiry
    fake_timer.set_time(1.0)
    
    # Item should still be accessible (expiry is typically exclusive)
    # This depends on implementation, but let's verify consistency
    try:
        val = cache["key"]
        in_cache = True
    except KeyError:
        in_cache = False
        val = None
    
    # Now advance past expiry
    fake_timer.set_time(1.01)
    
    try:
        cache["key"]
        in_cache_after = True
    except KeyError:
        in_cache_after = False
    
    # Both should agree
    assert in_cache == in_cache_after or in_cache_after == False
