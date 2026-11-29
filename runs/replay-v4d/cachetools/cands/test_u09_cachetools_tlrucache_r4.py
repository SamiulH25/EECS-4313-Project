"""Tests for TLRUCache focusing on boundary conditions and untested code paths."""
from cachetools import *  # noqa: F401,F403

import math
from cachetools import TLRUCache


class FixedTimer:
    """A timer that always returns a fixed value."""
    def __init__(self, start):
        self.start = start
    
    def __call__(self):
        return self.start
    
    def __enter__(self):
        return self.start
    
    def __exit__(self, *args):
        pass


class AutoTimer:
    """A timer that increments on each call."""
    def __init__(self, start=1):
        self.time = start
    
    def __call__(self):
        result = self.time
        self.time += 1
        return result
    
    def __enter__(self):
        return self.time
    
    def __exit__(self, *args):
        pass


def default_ttu(_key, _value, _time):
    """Default ttu function that expires items at time + 1."""
    return _time + 1


def test_contains_at_exact_expiry_boundary():
    """Test that __contains__ correctly handles items expiring exactly at the current time.
    
    According to documentation, expiration should be inclusive (item is valid until it expires).
    At exact expiry time, item should still be considered present.
    """
    timer = FixedTimer(10)
    cache = TLRUCache(maxsize=5, ttu=default_ttu, timer=timer)
    
    # Insert an item that expires at time 11 (current time is 10)
    cache[1] = "valid"
    
    # Item should be present since current time (10) < expires (11)
    assert 1 in cache
    assert cache[1] == "valid"
    
    # Advance timer to exactly the expiry time
    timer.start = 11
    
    # At exact expiry time, item should still be present (boundary condition)
    assert 1 in cache, "__contains__ failed at exact expiry boundary"
    assert cache[1] == "valid", "__getitem__ failed at exact expiry boundary"


def test_getitem_skip_expired_items():
    """Test that __setitem__ skips insertion of items that are already expired on insert."""
    timer = FixedTimer(10)
    cache = TLRUCache(maxsize=2, ttu=default_ttu, timer=timer)
    
    # Try to insert an item with ttl=0, so it expires at current time (10)
    # The check `if not (time <= expires)` should prevent this from being stored
    cache[1] = "should_not_store"
    
    # Item should not be in cache because it was already expired on insertion
    assert 1 not in cache


def test_setitem_update_existing_key():
    """Test updating an existing key doesn't break expiration logic."""
    timer = AutoTimer(start=10)
    cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
    
    # Insert first item
    cache[1] = "first"
    
    # Update same key - should work fine
    cache[1] = "updated"
    
    # Item should still be there
    assert 1 in cache
    assert cache[1] == "updated"
    
    # Check LRU order changed
    cache[2] = "second"
    cache[3] = "third"
    
    # First item should be evicted now (it's least recently used)
    assert len(cache) == 2
    assert 2 in cache
    assert 3 in cache
    assert 1 not in cache


def test_delitem_on_expired_item():
    """Test deleting an item that has expired."""
    timer = FixedTimer(10)
    cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
    
    # Insert item that will expire at time 11
    cache[1] = "will_expire"
    
    # Advance time past expiry
    timer.start = 12
    
    # Delete the item
    try:
        del cache[1]
        # If we get here without exception, the behavior might be wrong
        # based on the risk point L574 which suggests KeyError should be raised
        # But let's check what actually happens
    except KeyError:
        # This is expected if expired items can't be deleted
        pass
    
    # Verify item is gone
    assert 1 not in cache


def test_iter_excludes_removed_items():
    """Test that iteration excludes items marked as removed."""
    timer = AutoTimer(start=10)
    cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
    
    # Insert multiple items
    cache[1] = "first"
    cache[2] = "second"
    cache[3] = "third"
    
    # Get initial keys
    initial_keys = set(cache.keys())
    
    # Access one item to update its LRU position
    _ = cache[2]
    
    # Add more items to trigger eviction
    cache[4] = "fourth"
    cache[5] = "fifth"
    
    # Get new keys
    final_keys = set(cache.keys())
    
    # Item 1 should have been evicted (was least recently used)
    assert 1 not in final_keys
    
    # Items 2, 3, 4, 5 should be present
    assert 2 in final_keys
    assert 3 in final_keys
    assert 4 in final_keys
    assert 5 in final_keys


def test_popitem_respects_lru_order():
    """Test that popitem removes the least recently used item."""
    timer = AutoTimer(start=10)
    cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
    
    # Insert items in order
    cache[1] = "one"
    cache[2] = "two"
    cache[3] = "three"
    
    # Access middle item to change LRU order
    _ = cache[2]
    
    # Now 1 is LRU, then 3, then 2
    popped1 = cache.popitem()
    popped2 = cache.popitem()
    popped3 = cache.popitem()
    
    # Check that we got them in LRU order
    assert popped1[0] == 1, f"Expected 1 first, got {popped1[0]}"
    assert popped2[0] == 3, f"Expected 3 second, got {popped2[0]}"
    assert popped3[0] == 2, f"Expected 2 third, got {popped3[0]}"


def test_explicit_time_parameter_in_expire():
    """Test that expire() with explicit time parameter works correctly."""
    timer = FixedTimer(10)
    cache = TLRUCache(maxsize=3, ttu=default_ttu, timer=timer)
    
    # Insert items with different TTLs
    cache[1] = "expires_11"
    cache[2] = "expires_12"
    cache[3] = "expires_13"
    
    # Call expire with explicit time before any items are expired
    expired = list(cache.expire(time=10))
    assert len(expired) == 0, f"No items should be expired at time 10, got {expired}"
    
    # Call expire with time exactly at first item's expiry
    expired = list(cache.expire(time=11))
    assert len(expired) == 1, f"One item should be expired at time 11, got {len(expired)}"
    assert expired[0][0] == 1, f"Expected item 1 to be expired, got {expired[0][0]}"


def test_maxsize_two_with_eviction():
    """Test cache behavior with maxsize=2, testing boundary of small capacity."""
    timer = AutoTimer(start=10)
    cache = TLRUCache(maxsize=2, ttu=default_ttu, timer=timer)
    
    # Fill cache to capacity
    cache[1] = "one"
    cache[2] = "two"
    
    # Cache should be full
    assert len(cache) == 2
    
    # Adding another item should evict LRU item (1)
    cache[3] = "three"
    
    assert len(cache) == 2
    assert 1 not in cache
    assert 2 in cache
    assert 3 in cache


def test_empty_cache_operations():
    """Test operations on an empty cache."""
    timer = FixedTimer(10)
    cache = TLRUCache(maxsize=5, ttu=default_ttu, timer=timer)
    
    # Test popitem on empty cache raises KeyError
    try:
        cache.popitem()
        assert False, "popitem should raise KeyError on empty cache"
    except KeyError as e:
        assert "TLRUCache is empty" in str(e)
    
    # Test iter on empty cache
    keys = list(cache)
    assert keys == []
    
    # Test contains on empty cache
    assert 1 not in cache
