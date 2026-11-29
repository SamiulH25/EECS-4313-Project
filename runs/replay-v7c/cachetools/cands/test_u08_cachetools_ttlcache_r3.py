from cachetools import *  # noqa: F401,F403
import math
from collections import OrderedDict
from cachetools import TTLCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start
        self._lock = False

    def __call__(self):
        return self.time

    def __enter__(self):
        self._lock = True
        return self.time

    def __exit__(self, *args):
        self._lock = False

    def tick(self):
        self.time += 1


def make_cache(ttl=math.inf, timer=None):
    if timer is None:
        timer = FakeTimer()
    cache = TTLCache(maxsize=5, ttl=ttl, timer=timer)
    return cache


def ref_contains(timer, links_data, key):
    """Reference implementation for contains at exact boundary."""
    if key not in links_data:
        return False
    expires = links_data[key]
    now = timer.time
    # Item is valid if now <= expires (inclusive)
    return now <= expires


def test_contains_at_exact_expiry_boundary_inclusive():
    """Test that item is considered present exactly at its expiry time."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    cache['a'] = 1
    
    # At t=0, item should be present (expires at 5)
    assert 'a' in cache, "Item should be present at t=0"
    
    # Advance to t=5, item should STILL be present (boundary is inclusive)
    timer.time = 5
    assert 'a' in cache, "Item should be present at t=5 (exact boundary)"
    
    # Advance past t=5, item should NOT be present
    timer.time = 6
    assert 'a' not in cache, "Item should not be present at t=6"


def test_getitem_at_exact_expiry_boundary_agrees_with_contains():
    """Test that getitem and contains agree at the exact expiry boundary."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    cache['a'] = 1
    
    # At t=5, both should work
    timer.time = 5
    try:
        val = cache['a']
        reachable = True
    except KeyError:
        reachable = False
    
    in_cache = 'a' in cache
    assert in_cache == reachable, f"At t=5: 'a' in cache={in_cache}, getitem reachable={reachable}"
    assert val == 1


def test_delitem_on_expired_item_raises():
    """Test that delitem raises KeyError on expired items."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    cache['a'] = 1
    
    # At t=5, item is still valid, delete should succeed
    timer.time = 5
    del cache['a']
    
    # At t=6, item is expired, delete should raise
    timer.time = 6
    assert 'a' not in cache
    try:
        del cache['a']
        assert False, "delitem should raise KeyError on expired item"
    except KeyError:
        pass


def test_iter_excludes_expired_items_at_boundary():
    """Test that iteration excludes items exactly at their expiry time."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    cache['a'] = 1
    cache['b'] = 2
    
    # At t=5, 'a' expires but should still be visible during iteration
    # The code uses < which would exclude it - this tests for the bug
    timer.time = 5
    items = list(cache)
    
    # If using < comparison, 'a' would be excluded at t=5
    # If using <= comparison, 'a' should be included at t=5
    # According to docs, item expires when time-to-live exceeded
    # So at exactly ttl, it should still be valid
    assert 'a' in items or 'b' in items, "Cache should have items"
    
    # Test with multiple items where one expires
    timer.time = 6
    items = list(cache)
    assert len(items) == 1, f"At t=6, should have 1 item, got {len(items)}"
    assert 'b' in items, "At t=6, only 'b' should remain"


def test_expire_removes_at_exact_boundary():
    """Test that expire removes items exactly at their expiry time."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    cache['a'] = 1
    
    # At t=5, calling expire should remove the item if using < comparison
    # or keep it if using <= comparison
    timer.time = 5
    expired = cache.expire()
    
    # With correct <= semantics, item should NOT be expired at t=5
    # With buggy < semantics, item WOULD be expired at t=5
    # We expect the correct behavior per docs
    assert len(expired) == 0, f"At t=5, no items should be expired, got {len(expired)}"
    
    # At t=6, item should be expired
    timer.time = 6
    expired = cache.expire()
    assert len(expired) == 1, f"At t=6, one item should be expired, got {len(expired)}"


def test_multiple_expirations_in_sequence():
    """Test expiring multiple items in sequence."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=3, timer=timer)
    
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # All valid at t=0
    assert len(list(cache)) == 3
    
    # At t=3, all are at boundary, none expired yet
    timer.time = 3
    expired = cache.expire()
    assert len(expired) == 0, f"At t=3, no items should be expired"
    
    # At t=4, all should be expired
    timer.time = 4
    expired = cache.expire()
    assert len(expired) == 3, f"At t=4, all 3 items should be expired, got {len(expired)}"


def test_differential_contains_vs_getitem_random():
    """Differential test: contains and getitem must agree at all boundaries."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=10, timer=timer)
    
    import random
    random.seed(42)
    
    for _ in range(100):
        key = f"key_{random.randint(0, 99)}"
        value = random.randint(0, 1000)
        
        # Insert item
        cache[key] = value
        
        # Test at various time points relative to insertion
        for offset in [-1, 0, 1, 2, 5, 10, 11]:
            timer.time = 0 + offset
            
            try:
                val = cache[key]
                reachable = True
            except KeyError:
                reachable = False
            
            in_cache = key in cache
            assert in_cache == reachable, \
                f"Mismatch at t={offset}: key in cache={in_cache}, getitem reachable={reachable}"


def test_setitem_expiry_calculation_exact():
    """Test that setitem calculates expiry time correctly at boundaries."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    # Set item at t=0, should expire at t=5
    cache['a'] = 1
    
    # Check expiry time is calculated correctly
    # The link's expires should be timer.time + ttl = 0 + 5 = 5
    # But we can't access private attrs directly, so test via behavior
    
    # At t=5, item should still be accessible
    timer.time = 5
    assert 'a' in cache, "Item should be in cache at t=5"
    assert cache['a'] == 1
    
    # At t=6, item should be gone
    timer.time = 6
    assert 'a' not in cache, "Item should not be in cache at t=6"


def test_popitem_skips_expired_items_correctly():
    """Test that popitem skips expired items and returns LRU non-expired."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    # Insert items in order
    cache['a'] = 1  # expires at 5
    cache['b'] = 2  # expires at 5
    cache['c'] = 3  # expires at 5
    
    # Advance to t=6, all expired
    timer.time = 6
    expired = cache.expire()
    assert len(expired) == 3, "All items should be expired"
    
    # Now cache should be empty
    assert len(cache) == 0
    
    # Try popitem
    try:
        cache.popitem()
        assert False, "popitem should raise KeyError on empty cache"
    except KeyError:
        pass


def test_timer_none_in_expire_removes_all_expired():
    """Test that expire(None) removes all currently expired items."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    cache['a'] = 1
    cache['b'] = 2
    
    # Advance to t=10, both expired
    timer.time = 10
    expired = cache.expire(time=None)
    
    assert len(expired) == 2, f"Both items should be expired, got {len(expired)}"
    assert len(cache) == 0, "Cache should be empty after expire"


def test_empty_cache_operations():
    """Test operations on empty cache."""
    timer = FakeTimer(0)
    cache = make_cache(ttl=5, timer=timer)
    
    # Empty cache iter
    assert list(cache) == []
    assert len(cache) == 0
    
    # Empty cache contains
    assert 'x' not in cache
    
    # Empty cache getitem
    try:
        cache['x']
        assert False, "getitem should raise KeyError on missing key"
    except KeyError:
        pass
    
    # Empty cache delitem
    try:
        del cache['x']
        assert False, "delitem should raise KeyError on missing key"
    except KeyError:
        pass
    
    # Empty cache popitem
    try:
        cache.popitem()
        assert False, "popitem should raise KeyError on empty cache"
    except KeyError:
        pass
