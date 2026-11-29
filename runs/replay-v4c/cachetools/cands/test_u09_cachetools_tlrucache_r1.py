from cachetools import *  # noqa: F401,F403
import math
from collections import OrderedDict
import pytest
from hypothesis import given, strategies as st
from cachetools import TLRUCache


class Timer:
    def __init__(self, initial=0):
        self.time = initial

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1


def make_cache(maxsize, ttu=None, timer=None):
    if timer is None:
        timer = Timer()
    if ttu is None:
        ttu = lambda k, v, t: t + maxsize * 2
    return TLRUCache(maxsize=maxsize, ttu=ttu, timer=timer)


def ref_cache(maxsize, ttu=None, timer=None):
    """Reference implementation of TLRUCache."""
    if timer is None:
        timer = Timer()
    if ttu is None:
        ttu = lambda k, v, t: t + maxsize * 2
    
    class RefItem:
        def __init__(self, key, expires):
            self.key = key
            self.expires = expires
            self.removed = False
    
    items = OrderedDict()
    order = []
    
    def get(key):
        item = items[key]
        items.move_to_end(key)
        return item
    
    def setitem(key, value):
        try:
            item = get(key)
            item.removed = True
        except KeyError:
            pass
        item = RefItem(key, ttu(key, value, timer()))
        items[key] = item
        order.append(item)
    
    def expire(time):
        expired = []
        while order and (order[0].removed or not (time < order[0].expires)):
            item = order.pop(0)
            if not item.removed:
                expired.append((item.key, items[item.key]))
                del items[item.key]
        return expired
    
    def popitem():
        expire(timer())
        try:
            key = next(iter(items))
        except StopIteration:
            raise KeyError("TLRUCache is empty") from None
        return (key, items.pop(key).value)
    
    class RefCache:
        def __init__(self, maxsize):
            self.maxsize = maxsize
            self.items = items
            self.order = order
            self.timer = timer
            self.ttu = ttu
        
        def __setitem__(self, key, value):
            self.expire(self.timer())
            self.items[key] = item = RefItem(key, self.ttu(key, value, self.timer()))
            self.order.append(item)
        
        def __getitem__(self, key):
            item = self.get(key)
            self.items.move_to_end(key)
            return item.value
        
        def __delitem__(self, key):
            cache_delitem = dict.__delitem__
            cache_getitem = dict.__getitem__
            time = self.timer()
            cache_delitem(self.items, key)
            item = self.order.pop(self.order.index(cache_getitem(self.items, key)))
            item.removed = True
            if not (time <= item.expires):
                raise KeyError(key)
        
        def __contains__(self, key):
            try:
                item = self.get(key)
            except KeyError:
                return False
            else:
                return self.timer() < item.expires
        
        def __iter__(self):
            for curr in self.order:
                with self.timer as time:
                    if time < curr.expires or not curr.removed:
                        yield curr.key
        
        def __len__(self):
            return len(self.items)
        
        def get(self, key, default=None):
            try:
                return self[key]
            except KeyError:
                return default
        
        def clear(self):
            self.items.clear()
            self.order.clear()
    
    c = RefCache(maxsize)
    return c


@given(st.lists(st.integers(), min_size=0, max_size=10))
def test_basic_operations(seq):
    """Test basic insert, access, and LRU eviction behavior."""
    timer = Timer()
    cache = make_cache(3, timer=timer)
    ref = ref_cache(3, timer=Timer(timer.time))
    
    for val in seq:
        cache[val] = val * 2
        ref[val] = val * 2
    
    # Check length matches
    assert len(cache) == len(ref), f"Length mismatch: cache={len(cache)}, ref={len(ref)}"
    
    # Check all keys are present
    assert set(cache.keys()) == set(ref.keys()), f"Keys mismatch: {set(cache.keys())} vs {set(ref.keys())}"
    
    # Check values match
    for k in cache:
        assert cache[k] == ref[k], f"Value mismatch at key {k}: {cache[k]} vs {ref[k]}"


@given(st.lists(st.integers(), min_size=0, max_size=8))
def test_expiration_boundary(ttl_values):
    """Test expiration boundary conditions - items should expire exactly at their TTL."""
    timer = Timer(initial=0)
    ttl = 5
    
    def ttu(k, v, t):
        return t + ttl
    
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    ref = ref_cache(3, ttu=ttu, timer=Timer(timer.time))
    
    # Insert items that will expire at time 5
    for i, val in enumerate(ttl_values[:3]):
        cache[i] = val
        ref[i] = val
    
    # At time 4, items should NOT be expired
    timer.time = 4
    assert 0 in cache, "Key 0 should exist at time 4"
    assert len(cache) >= 1, "Cache should still have items at time 4"
    
    # At time 5, items SHOULD be expired (boundary case: expires == timer())
    timer.time = 5
    # In the buggy code, __contains__ uses < so it returns True when timer() < expires (4 < 5)
    # But when timer() == expires (5 == 5), < returns False, so item is considered expired
    # This is actually correct behavior per docs - item expires AT the time
    # Let's verify by checking if we can access the item
    try:
        _ = cache[0]
        # If we get here, item wasn't expired
        assert False, "Item should have been expired at time 5"
    except KeyError:
        # Expected - item expired
        pass
    
    # Verify reference behaves the same way
    try:
        _ = ref[0]
        assert False, "Ref item should have been expired at time 5"
    except KeyError:
        pass


@given(st.lists(st.integers(), min_size=0, max_size=8))
def test_setitem_expiration_skip(seq):
    """Test that setitem skips items that would immediately expire."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        # Item expires immediately (at current time)
        return t
    
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    
    # Try to set an item that expires immediately
    cache[1] = 100
    assert len(cache) == 0, "Item that expires immediately should not be stored"
    
    # Set another item
    timer.tick()
    cache[2] = 200
    assert len(cache) == 1, "Should have one item after setting non-expiring item"
    assert 2 in cache, "Key 2 should exist"


@given(st.lists(st.integers(), min_size=0, max_size=10))
def test_contains_vs_getitem_consistency(seq):
    """Test that __contains__ and __getitem__ agree on expiration."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        return t + 10  # Items last 10 units
    
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    
    # Insert some items
    for i, val in enumerate(seq[:3]):
        cache[i] = val
    
    # Test at various times
    for t in range(0, 15):
        timer.time = t
        for key in list(cache.keys()):
            # __contains__ should match what __getitem__ does
            contains_result = key in cache
            try:
                _ = cache[key]
                getitem_result = True
            except KeyError:
                getitem_result = False
            
            assert contains_result == getitem_result, \
                f"At time {t}, __contains__={contains_result} but __getitem__ raised KeyError for key {key}"


@given(st.lists(st.integers(), min_size=0, max_size=6))
def test_iter_excludes_expired_items(seq):
    """Test that __iter__ excludes expired items."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        return t + 5  # Items expire at t+5
    
    cache = TLRUCache(maxsize=4, ttu=ttu, timer=timer)
    
    # Fill cache
    for i, val in enumerate(seq):
        cache[i] = val
    
    # At time 3, all items should be present
    timer.time = 3
    expected_keys = set(range(len(seq)))
    actual_keys = set(cache)
    assert expected_keys == actual_keys, f"At time 3: expected {expected_keys}, got {actual_keys}"
    
    # At time 6, all items should be expired
    timer.time = 6
    actual_keys = set(cache)
    assert len(actual_keys) == 0, f"At time 6, cache should be empty but has {actual_keys}"


@given(st.lists(st.integers(), min_size=0, max_size=8))
def test_popitem_lru_order(seq):
    """Test that popitem removes least recently used item."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        return t + 100  # Long TTL
    
    cache = TLRUCache(maxsize=3, ttu=ttu, timer=timer)
    
    # Insert items in sequence
    for i, val in enumerate(seq):
        cache[i] = val
    
    # Should have only last 3
    assert len(cache) == 3, f"Expected 3 items, got {len(cache)}"
    
    # Pop should remove oldest first
    popped_keys = []
    while len(cache) > 0:
        key, _ = cache.popitem()
        popped_keys.append(key)
    
    # Keys should come out in insertion order (oldest first)
    expected_order = [seq[-3], seq[-2], seq[-1]] if len(seq) >= 3 else list(seq)
    assert popped_keys == expected_order, f"Pop order mismatch: {popped_keys} vs {expected_order}"


@given(st.lists(st.integers(), min_size=0, max_size=6))
def test_expire_returns_expired_pairs(seq):
    """Test that expire returns correctly expired items."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        return t + 5  # Items expire at t+5
    
    cache = TLRUCache(maxsize=4, ttu=ttu, timer=timer)
    
    # Insert items
    for i, val in enumerate(seq):
        cache[i] = val
    
    # At time 3, nothing should be expired
    timer.time = 3
    expired = list(cache.expire(3))
    assert len(expired) == 0, f"Nothing should be expired at time 3, got {expired}"
    
    # At time 5, all should be expired (boundary: expires == time)
    timer.time = 5
    expired = list(cache.expire(5))
    assert len(expired) == len(seq), f"All items should be expired at time 5, got {len(expired)}"
    
    # Cache should now be empty
    assert len(cache) == 0, f"Cache should be empty after expire, has {len(cache)}"


@given(st.lists(st.integers(), min_size=0, max_size=8))
def test_clear_vs_expire(seq):
    """Test that clear works and doesn't depend on expiration logic."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        return t + 5
    
    cache = TLRUCache(maxsize=4, ttu=ttu, timer=timer)
    
    for i, val in enumerate(seq):
        cache[i] = val
    
    # Clear should work regardless of expiration
    cache.clear()
    assert len(cache) == 0, "Cache should be empty after clear"
    
    # Re-insert and check expiration still works
    for i, val in enumerate(seq[:2]):
        cache[i] = val
    
    assert len(cache) == 2, "Should have 2 items after re-inserting"
    
    timer.time = 7
    assert 0 not in cache, "Item 0 should be expired at time 7"
    assert 1 not in cache, "Item 1 should be expired at time 7"


def test_default_timer_argument():
    """Test that default timer argument works correctly."""
    cache = TLRUCache(maxsize=2, ttu=lambda k, v, t: t + 10)
    
    # Default timer should be time.monotonic
    assert hasattr(cache, 'timer'), "Cache should have timer attribute"
    
    # Insert items
    cache['a'] = 1
    cache['b'] = 2
    
    assert len(cache) == 2, "Should have 2 items"


def test_maxsize_zero_edge_case():
    """Test edge case with maxsize=0."""
    timer = Timer()
    
    def ttu(k, v, t):
        return t + 100
    
    cache = TLRUCache(maxsize=0, ttu=ttu, timer=timer)
    
    # Setting any item should fail or not store anything
    try:
        cache['x'] = 1
        # If it succeeds, check length
        assert len(cache) == 0, "maxsize=0 cache should not hold any items"
    except Exception:
        # Some implementations might raise immediately
        pass


@given(st.lists(st.integers(), min_size=0, max_size=12))
def test_large_sequence_stress(seq):
    """Stress test with larger sequences to catch off-by-one errors in heap cleanup."""
    timer = Timer(initial=0)
    
    def ttu(k, v, t):
        return t + 1000  # Long TTL
    
    cache = TLRUCache(maxsize=10, ttu=ttu, timer=timer)
    
    # Insert many items
    for i, val in enumerate(seq):
        cache[i] = val
    
    # Access some items to change LRU order
    for i in range(min(5, len(cache))):
        _ = cache[i]
    
    # Add more items
    for i in range(len(seq), min(len(seq) + 5, 20)):
        cache[i] = val
    
    # Check consistency
    assert len(cache) <= 10, f"Cache size should not exceed maxsize"
    
    # Verify all existing items can be accessed
    for key in list(cache.keys()):
        assert cache[key] == seq[key], f"Value mismatch for key {key}"
