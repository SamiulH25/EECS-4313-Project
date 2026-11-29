from cachetools import *  # noqa: F401,F403
import math
from collections import OrderedDict
from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start
        self.call_count = 0

    def __call__(self):
        self.call_count += 1
        return self.time

    def tick(self):
        self.time += 1
        return self.time


def default_ttu(key, value, time):
    return time + 1


def test_contains_boundary_equal_expires():
    """Test that __contains__ returns True when timer() == expires (boundary)."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=default_ttu, timer=timer)
    
    # Set item with expiry at time 5
    cache[1] = "value1"
    
    # Advance timer to exactly the expiry time
    timer.time = 5
    
    # At exact boundary, item should still be considered valid (expires is inclusive)
    assert 1 in cache, "Item should be present when timer() == expires"


def test_getitem_boundary_equal_expires():
    """Test that __getitem__ returns value when timer() == expires (boundary)."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=default_ttu, timer=timer)
    
    # Set item with expiry at time 5
    cache[1] = "value1"
    
    # Advance timer to exactly the expiry time
    timer.time = 5
    
    # At exact boundary, item should be accessible
    assert cache[1] == "value1", "Item should be retrievable when timer() == expires"


def test_iter_boundary_equal_expires():
    """Test that __iter__ yields items when timer() == expires (boundary)."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=default_ttu, timer=timer)
    
    # Add items
    for i in range(3):
        cache[i] = f"value{i}"
    
    # Advance timer to exactly the expiry time of all items
    timer.time = 4  # All items expire at time 4+1=5? No, let's check
    
    # Actually, with default_ttu returning time+1, items expire at time+1
    # So if we set at time 0, they expire at time 1
    # Let's redo with explicit timing
    
    timer2 = FakeTimer(0)
    cache2 = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer2)
    
    for i in range(3):
        cache2[i] = f"value{i}"
    
    # Items expire at time 10
    timer2.time = 10
    
    # At exact boundary, items should still be iterable
    items = list(cache2)
    assert len(items) == 3, f"All items should be iterable at boundary, got {len(items)}"


def test_setitem_boundary_equal_expires():
    """Test that __setitem__ accepts items when time == expires."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    
    # Try to set an item where current time equals expiry
    timer.time = 10
    cache["new_key"] = "new_value"
    
    # Item should have been added since time == expires is acceptable
    assert "new_key" in cache, "Item should be added when time == expires"


def test_delitem_boundary_equal_expires():
    """Test that __delitem__ works when time == expires."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    
    cache["key"] = "value"
    
    # Advance to exact expiry time
    timer.time = 10
    
    # Should be able to delete
    del cache["key"]
    
    assert "key" not in cache, "Item should be deletable when time == expires"


def test_expire_with_explicit_time_at_boundary():
    """Test that expire() removes items when time == expires."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    
    cache["key"] = "value"
    
    # Call expire with time exactly at expiry
    expired = list(cache.expire(10))
    
    # At exact boundary, item should NOT be expired yet
    assert len(expired) == 0, "Item should not be expired when time == expires"


def test_clear_then_add_after_expiry():
    """Test that clearing and re-adding works correctly after items would expire."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    
    # Add items
    cache[1] = "v1"
    cache[2] = "v2"
    
    # Advance past expiry
    timer.time = 10
    
    # Clear cache
    cache.clear()
    
    # Add new items
    cache[3] = "v3"
    cache[4] = "v4"
    
    assert len(cache) == 2, "Cache should have 2 items after clear and add"


def test_custom_ttl_different_values():
    """Test that custom TTL values work correctly with different expiration times."""
    timer = FakeTimer(0)
    
    def varying_ttl(k, v, t):
        # Different TTL based on key
        return t + int(k) * 5
    
    cache = TLRUCache(maxsize=10, ttu=varying_ttl, timer=timer)
    
    # Add items with different TTLs
    cache[1] = "v1"   # Expires at 5
    cache[2] = "v2"   # Expires at 10
    cache[3] = "v3"   # Expires at 15
    
    # Check all are present initially
    assert 1 in cache
    assert 2 in cache
    assert 3 in cache
    
    # Advance to time 7 - only key 1 should be expired
    timer.time = 7
    
    # Key 1 should no longer be in cache
    assert 1 not in cache, "Key 1 should be expired at time 7"
    assert 2 in cache, "Key 2 should still be valid at time 7"
    assert 3 in cache, "Key 3 should still be valid at time 7"


def test_popitem_removes_lru_item_respects_expiry():
    """Test that popitem respects both LRU order and expiry."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 10, timer=timer)
    
    # Fill cache
    cache[1] = "v1"
    cache[2] = "v2"
    cache[3] = "v3"
    
    # Advance past expiry
    timer.time = 20
    
    # Now popitem should raise KeyError due to expiry
    try:
        cache.popitem()
        assert False, "popitem should raise KeyError when all items are expired"
    except KeyError:
        pass  # Expected


def test_multiple_operations_consistency():
    """Test consistency across multiple operations with a reference model."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=5, ttu=lambda k, v, t: t + 10, timer=timer)
    
    # Build reference model
    ref_model = {}
    
    # Perform sequence of operations
    for op in ["set", "get", "del", "set", "get"]:
        if op == "set":
            key = str(timer.time)
            cache[key] = "value"
            ref_model[key] = "value"
        elif op == "get":
            key = str(timer.time)
            val = cache.get(key, None)
            ref_val = ref_model.get(key, None)
            assert val == ref_val, f"Get mismatch at time {timer.time}: cache={val}, ref={ref_val}"
        elif op == "del":
            key = str(timer.time)
            if key in cache:
                del cache[key]
                del ref_model[key]
        
        timer.tick()
    
    # Final state comparison
    assert len(cache) == len(ref_model), f"Final length mismatch: cache={len(cache)}, ref={len(ref_model)}"
    for k in cache:
        assert k in ref_model, f"Key {k} in cache but not in reference"
        assert cache[k] == ref_model[k], f"Value mismatch for key {k}"


def test_contains_agrees_with_iter_at_boundary():
    """Test that __contains__ agrees with __iter__ at expiry boundary."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    
    for i in range(5):
        cache[i] = f"value{i}"
    
    # Test at exact expiry boundary
    timer.time = 10
    
    # Get items from iterator
    iter_items = set(cache)
    
    # Check each item
    for i in range(5):
        contains_result = (i in cache)
        iter_result = i in iter_items
        assert contains_result == iter_result, \
            f"At boundary time=10, 'in' disagrees with iter for key {i}: {contains_result} vs {iter_result}"


def test_setitem_skips_when_already_expired():
    """Test that setitem skips adding when the computed expiry has already passed."""
    timer = FakeTimer(100)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 5, timer=timer)
    
    # Current time is 100, item would expire at 105
    # But wait, the check is `not (time <= expires)` which means skip if time > expires
    # So at time 100, expires=105, 100 <= 105 is True, so it doesn't skip
    
    # Let's test when time > expires
    timer.time = 110
    cache["expired"] = "should_skip"
    
    # The item should not be added because time (110) > expires (105)
    # Wait, let me re-read the code...
    # Line 555: if not (time <= expires): return  # skip expired items
    # This means: if time > expires, skip
    
    # With ttu returning t+5, at time 110, expires = 115
    # So 110 <= 115 is True, so we don't skip
    
    # To trigger the skip, we need a ttu that gives an earlier expiry
    def early_ttl(k, v, t):
        return t - 5  # Expires 5 seconds ago
    
    cache2 = TLRUCache(maxsize=10, ttu=early_ttl, timer=timer)
    cache2["early"] = "value"
    
    # At time 110, item expires at 105, so 110 > 105, should skip
    assert "early" not in cache2, "Early-expiring item should be skipped"
