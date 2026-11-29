"""Tests for TTLCache boundary conditions and consistency."""
from cachetools import *  # noqa: F401,F403

import pytest
from cachetools import TTLCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start
    
    def __call__(self):
        return self.time
    
    def tick(self):
        self.time += 1
    
    def set_time(self, t):
        self.time = t


def test_contains_at_exact_expiry_boundary():
    """Test that an item at exact expiry is considered expired (time < expires should fail)."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    
    # Set time to 0, insert with ttl=5, so expires at 5
    cache['a'] = 'value_a'
    
    # Advance time to exactly the expiry point (5 == 5)
    timer.set_time(5)
    
    # According to docs, items that have exceeded their TTL are not accessible.
    # At exact expiry, the item should still be accessible if we use <= comparison.
    # But the bug might use < which would make it expired at exactly 5.
    # Let's check what happens when we try to get it.
    assert cache['a'] == 'value_a', "Item should be accessible at exact expiry"


def test_getitem_at_exact_expiry_boundary():
    """Test that __getitem__ agrees with __contains__ at exact expiry."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=3, timer=timer)
    
    # Insert item at time 0, expires at 3
    cache['x'] = 'x_value'
    
    # Time moves to exactly 3
    timer.set_time(3)
    
    # Check both access methods agree
    contains_result = 'x' in cache
    try:
        get_result = cache['x']
        get_success = True
    except KeyError:
        get_success = False
    
    assert contains_result == get_success, f"Mismatch: in={contains_result}, get success={get_success}"


def test_expire_with_explicit_time_at_boundary():
    """Test expire method with explicit time parameter at exact boundary."""
    timer = FakeTimer(start=10)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    
    # Insert items at different times
    cache['a'] = 'a_val'  # expires at 15
    timer.tick()
    cache['b'] = 'b_val'  # expires at 16
    
    # Call expire with time exactly at 'a' expiry
    timer.set_time(15)
    expired = list(cache.expire(15))
    
    # If using < comparison, 'a' should NOT be expired at exactly 15
    assert len(expired) == 0, f"No items should be expired at exact boundary, got {expired}"


def test_iter_at_exact_expiry_boundary():
    """Test iterator includes items at exact expiry boundary."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=4, timer=timer)
    
    cache['first'] = 1
    cache['second'] = 2
    cache['third'] = 3
    
    # Move time to exactly the expiry of 'first' (inserted at 0, expires at 4)
    timer.set_time(4)
    
    # The iterator should include all items including those at exact expiry
    items = list(cache)
    assert 'first' in items, "Item at exact expiry should be in iterator"


def test_delitem_on_expired_item_raises():
    """Test that deleting an expired item raises KeyError."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=2, timer=timer)
    
    cache['to_delete'] = 'deleted_value'
    
    # Advance time past expiry
    timer.set_time(3)
    
    # Try to delete - should raise KeyError
    with pytest.raises(KeyError):
        del cache['to_delete']


def test_contains_agrees_with_list_at_boundary():
    """Cross-check contains vs iteration at expiry boundary."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    
    cache['boundary_item'] = 'val'
    
    # Exact expiry
    timer.set_time(5)
    
    # Both should agree
    assert ('boundary_item' in cache) == ('boundary_item' in list(cache))


def test_setitem_sets_correct_expiry():
    """Verify that setitem sets the correct expiration time."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=7, timer=timer)
    
    # Insert at time 0
    cache['test'] = 'value'
    
    # Expiry should be timer() + ttl = 0 + 7 = 7
    link = cache._TTLCache__links['test']
    assert link.expires == 7, f"Expected expiry at 7, got {link.expires}"


def test_timer_none_in_expire_removes_all_expired():
    """Test expire(None) removes all currently expired items."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=3, timer=timer)
    
    cache['old'] = 'old_val'
    timer.tick()
    cache['newer'] = 'newer_val'
    
    # Advance time past both expiries
    timer.set_time(10)
    
    # expire(None) should remove all expired items
    expired = list(cache.expire(None))
    assert len(expired) == 2, f"All items should be expired, got {len(expired)}"


def test_popitem_skips_expired_items():
    """Test popitem skips expired items and returns LRU non-expired."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=3, ttl=2, timer=timer)
    
    # Insert 3 items
    cache['a'] = 'a'
    cache['b'] = 'b'
    cache['c'] = 'c'
    
    # Advance time to expire 'a' (LRU) but not others
    timer.set_time(2)
    
    # popitem should skip 'a' and return 'b' (new LRU)
    key, value = cache.popitem()
    assert key == 'b', f"Expected 'b' as first non-expired, got '{key}'"


def test_multiple_expirations_in_sequence():
    """Test that multiple operations can trigger multiple expirations."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=5, ttl=2, timer=timer)
    
    # Fill cache
    for i in range(5):
        cache[i] = i
    
    # Advance time to expire first two
    timer.set_time(2)
    
    # Trigger a mutation to cause expiration
    cache[5] = 5
    
    # Should have removed items '0' and '1'
    assert 0 not in cache, "Item 0 should be expired"
    assert 1 not in cache, "Item 1 should be expired"
    assert 2 in cache, "Item 2 should still be valid"


def test_empty_cache_popitem_raises():
    """Test popitem on empty cache raises appropriate error."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    
    with pytest.raises(KeyError) as exc_info:
        cache.popitem()
    
    assert "TTLCache is empty" in str(exc_info.value), f"Wrong error message: {exc_info.value}"
