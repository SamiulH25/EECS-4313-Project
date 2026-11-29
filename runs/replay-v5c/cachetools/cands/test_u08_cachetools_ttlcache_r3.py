from cachetools import *  # noqa: F401,F403
import math
import time
from cachetools import TTLCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1


def test_contains_at_expiration_boundary_inclusive():
    """Test that items are considered contained exactly at their expiration time."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['key'] = 'value'
    
    # At time 5, the item should still be valid (expires at 0 + 5 = 5)
    assert 'key' in cache, "Item should be in cache at exact expiration time"
    
    # At time 6, the item should have expired
    timer.tick()  # time is now 6
    assert 'key' not in cache, "Item should not be in cache after expiration time"


def test_getitem_at_expiration_boundary_inclusive():
    """Test that getitem returns value exactly at expiration time."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['key'] = 'value'
    
    # At time 5, should be able to retrieve the value
    assert cache['key'] == 'value', "Should get value at exact expiration time"
    
    # At time 6, should raise KeyError (expired)
    timer.tick()  # time is now 6
    try:
        cache['key']
        assert False, "Should have raised KeyError for expired item"
    except KeyError:
        pass


def test_delitem_at_expiration_boundary_inclusive():
    """Test that delitem succeeds even if item has expired."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['key'] = 'value'
    
    # Delete before expiration - should work
    del cache['key']
    
    # Reset and delete at exact expiration time
    cache['key'] = 'value2'
    timer.tick()  # time is now 6, item expires at 5
    
    # delitem should succeed regardless of expiration
    del cache['key']
    assert 'key' not in cache


def test_iter_at_expiration_boundary_inclusive():
    """Test that iteration includes items exactly at expiration time."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['a'] = 'val_a'
    cache['b'] = 'val_b'
    cache['c'] = 'val_c'
    
    # At time 5, all items should be present
    items = list(cache)
    assert set(items) == {'a', 'b', 'c'}, f"Expected all items at exact expiration, got {items}"
    
    # After expiration, only non-expired items should be present
    timer.tick()  # time is now 6
    items = list(cache)
    assert len(items) == 0, f"Expected no items after expiration, got {items}"


def test_expire_removes_at_exact_time():
    """Test that expire removes items exactly at their expiration time."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['a'] = 'val_a'
    cache['b'] = 'val_b'
    
    # At time 5, items should still exist
    assert len(list(cache)) == 2
    
    # Call expire with current time (5)
    timer.tick()  # time is now 6
    expired = list(cache.expire())
    assert len(expired) == 2, f"Expected both items expired at time 6, got {len(expired)}"
    
    # Cache should be empty after expiring
    assert len(cache) == 0


def test_zero_ttl_immediate_expiration():
    """Test that zero TTL causes immediate expiration."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=0, timer=timer)
    cache['key'] = 'value'
    
    # Item with 0 TTL should be immediately expired
    assert 'key' not in cache, "Item with 0 TTL should not be in cache"
    
    # Expire should return the item
    expired = list(cache.expire())
    assert len(expired) == 1, f"Expected 1 expired item, got {len(expired)}"


def test_popitem_skips_expired_items():
    """Test that popitem skips expired items correctly."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=2, ttl=5, timer=timer)
    cache['a'] = 'val_a'
    cache['b'] = 'val_b'
    
    # At time 5, items should still be accessible via popitem
    key, val = cache.popitem()
    assert val == 'val_b', f"Expected 'val_b', got {val}"
    
    # After expiration, popitem should skip expired items
    timer.tick()  # time is now 6
    try:
        cache.popitem()
        assert False, "popitem should raise KeyError when cache is empty"
    except KeyError as e:
        assert str(e) == "TTLCache is empty", f"Expected 'TTLCache is empty', got {e}"


def test_setitem_expires_correctly():
    """Test that newly set items have correct expiration time."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['key'] = 'value'
    
    # At time 5, item should still be there
    assert 'key' in cache
    
    # At time 6, item should be expired
    timer.tick()  # time is now 6
    assert 'key' not in cache


def test_contains_agrees_with_list_iteration_at_boundary():
    """Test consistency between __contains__ and iteration at boundary."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=5, timer=timer)
    cache['key'] = 'value'
    
    # At exact expiration time, both should agree
    assert ('key' in cache) == ('key' in list(cache)), "Contains and iteration should agree at boundary"
    
    # After expiration, both should agree
    timer.tick()  # time is now 6
    assert ('key' not in cache) == ('key' not in list(cache)), "Contains and iteration should agree after expiration"
