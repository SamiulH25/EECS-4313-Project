"""Tests for TLRUCache focusing on untested boundary conditions and risk points."""
from cachetools import *  # noqa: F401,F403

import math
from collections import OrderedDict
from cachetools import TLRUCache


class FakeTimer:
    """A fake timer that returns a fixed value or increments on each call."""
    
    def __init__(self, start_time=0):
        self.time = start_time
        self.call_count = 0
    
    def __call__(self):
        return self.time
    
    def tick(self):
        self.time += 1
        self.call_count += 1
    
    @property
    def time(self):
        return self._time
    
    @time.setter
    def time(self, value):
        self._time = value


class FixedTtu:
    """Fixed time-to-use function that always returns the same expiration time."""
    
    def __init__(self, expires_at):
        self.expires_at = expires_at
    
    def __call__(self, key, value, now):
        return self.expires_at


def test_contains_agrees_with_getitem_at_exact_expiry():
    """Test that 'in' and getitem agree when item expires exactly at current time.
    
    According to docs, an item with expires == timer() should be considered expired.
    Both __contains__ and __getitem__ should treat this as expired.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(10)  # Item expires exactly at time 10
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['key'] = 'value'
    
    # At exact expiry boundary
    assert cache['key'] is None, "Expired item should return missing marker"
    assert 'key' not in cache, "'key' should not be in cache at exact expiry"


def test_delitem_raises_on_expired_item():
    """Test that delitem raises KeyError when trying to delete an expired item.
    
    Line 574 checks if item is expired before deletion. If expired, it should raise.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(5)  # Item expires at time 5
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['key'] = 'value'
    
    # Item is already expired (5 < 10)
    try:
        del cache['key']
        assert False, "Should have raised KeyError for expired item"
    except KeyError:
        pass  # Expected


def test_iter_excludes_expired_items_at_boundary():
    """Test that iteration excludes items that expire exactly at current time.
    
    Line 581 checks `time < curr.expires`. At equality, item should be excluded.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(10)  # Expires exactly at 10
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    
    # Both items should be expired
    items = list(cache)
    assert len(items) == 0, f"Expected no items, got {items}"


def test_setitem_at_exact_expiry_boundary_skips():
    """Test that setitem skips items that are already expired at insertion time.
    
    Line 555 checks `not (time <= expires)`. If time == expires, item should be skipped.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(10)  # Expires exactly at 10
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    
    # Inserting at exact expiry - should be skipped
    cache['key'] = 'value'
    assert len(cache) == 0, f"Item at exact expiry should be skipped, cache size is {len(cache)}"


def test_expire_removes_items_at_exact_boundary():
    """Test that expire removes items that expire exactly at the given time.
    
    Line 605 checks `not time < order[0].expires`. At equality, item should be removed.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(10)  # Expires exactly at 10
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    
    # Expire at exact boundary
    expired = cache.expire(10)
    assert len(expired) == 2, f"Expected 2 expired items, got {len(expired)}"


def test_cache_len_at_maxsize_after_expiry():
    """Test cache length after some items expire.
    
    When items expire, they should be removed from the cache, reducing its size.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(10)  # All items expire at 10
    
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    assert len(cache) == 3, "Cache should have 3 items initially"
    
    # After expiry, all items should be gone
    expired = cache.expire(10)
    assert len(expired) == 3, f"Expected 3 expired items, got {len(expired)}"
    assert len(cache) == 0, "Cache should be empty after expiring all items"


def test_iter_includes_non_removed_items_only():
    """Test that iteration only includes non-removed items.
    
    Line 581 has `or not curr.removed` condition. Removed items should never appear.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(math.inf)  # Never expires
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # Delete one item manually
    del cache['b']
    
    items = list(cache)
    assert 'b' not in items, "Deleted item should not appear in iteration"
    assert 'a' in items, "Non-deleted item should appear"
    assert 'c' in items, "Non-deleted item should appear"


def test_contains_false_for_item_not_yet_inserted():
    """Test that __contains__ correctly handles items that haven't been inserted yet.
    
    This tests the early exit in __contains__ when key doesn't exist.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(20)  # Far future expiry
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    
    assert 'nonexistent' not in cache, "Non-existent key should not be in cache"


def test_popitem_empty_cache_error_message():
    """Test popitem on empty cache produces correct error.
    
    Line 623 constructs error message. Should raise KeyError with appropriate message.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(20)
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    
    try:
        cache.popitem()
        assert False, "popitem on empty cache should raise KeyError"
    except KeyError as e:
        assert 'TLRUCache' in str(e), f"Error should mention TLRUCache, got: {e}"


def test_clear_respects_timer_and_ttl():
    """Test that clear() properly resets the cache state.
    
    Inherited from Cache class, but should work with TLRUCache's timing.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(20)
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['a'] = 1
    cache['b'] = 2
    
    assert len(cache) == 2
    
    cache.clear()
    
    assert len(cache) == 0, "Clear should make cache empty"
    assert 'a' not in cache, "Cleared key should not be in cache"
    assert 'b' not in cache, "Cleared key should not be in cache"


def test_get_default_for_expired_item():
    """Test that get() with default returns default for expired items.
    
    Similar to __getitem__, should handle expired items by returning default.
    """
    timer = FakeTimer(10)
    ttu = FixedTtu(5)  # Already expired
    
    cache = TLRUCache(maxsize=5, ttu=ttu, timer=timer)
    cache['key'] = 'value'
    
    result = cache.get('key', 'default')
    assert result == 'default', "get() should return default for expired item"
