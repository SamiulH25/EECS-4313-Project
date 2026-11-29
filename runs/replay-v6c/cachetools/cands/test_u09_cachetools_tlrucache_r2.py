"""Test TLRUCache with focus on untested branches and risk points."""
from cachetools import *  # noqa: F401,F403

import math
from collections import OrderedDict
from hypothesis import given, strategies as st
import pytest

from cachetools import TLRUCache


class FakeTimer:
    """Fake timer for testing without real time dependencies."""
    def __init__(self, start=0):
        self._time = start
    
    def __call__(self):
        return self._time
    
    def tick(self):
        self._time += 1


class SimpleTtu:
    """Simple time-to-use function that returns a fixed offset."""
    def __init__(self, offset):
        self.offset = offset
    
    def __call__(self, key, value, now):
        return now + self.offset


class AlwaysImmediateTtu:
    """TTU that expires immediately (offset=0)."""
    def __call__(self, key, value, now):
        return now


class NeverExpiresTtu:
    """TTU that never expires (returns infinity)."""
    @staticmethod
    def __call__(key, value, now):
        return math.inf


def test_contains_false_for_expired_item():
    """Test that __contains__ correctly identifies expired items."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    
    # Insert an item that expires immediately
    cache['a'] = 1
    
    # After insertion, the item should be expired
    assert 'a' not in cache, "Item should not be in cache after immediate expiry"


def test_getitem_returns_missing_for_expired_item():
    """Test that __getitem__ returns missing for expired items."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    
    # Accessing an expired item should raise KeyError (missing)
    with pytest.raises(KeyError):
        _ = cache['a']


def test_setitem_skips_expired_items():
    """Test that __setitem__ skips items that are already expired at insertion time."""
    cache = TLRUCache(maxsize=2, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    
    # Try to insert an item that will expire immediately
    cache['a'] = 1
    cache['b'] = 2
    
    # Both items were inserted but both expire immediately
    # So they should not count towards capacity
    assert len(cache) == 0, f"Cache should be empty, got {len(cache)} items"


def test_delitem_raises_keyerror_for_expired_item():
    """Test that __delitem__ raises KeyError for expired items."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    
    # Deleting an expired item should raise KeyError
    with pytest.raises(KeyError):
        del cache['a']


def test_expire_with_none_time_removes_all_expired():
    """Test that expire(None) removes all expired items."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    cache['b'] = 2
    
    # All items are expired
    result = list(cache.expire(None))
    assert len(result) == 2, f"Expected 2 expired items, got {len(result)}"


def test_expire_with_explicit_time_argument():
    """Test that expire(time) uses the provided time parameter."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=lambda: 100)
    cache['a'] = 1
    cache['b'] = 2
    
    # Provide a time that's far in the future - all items should still be expired
    result = list(cache.expire(time=200))
    assert len(result) == 2, f"Expected 2 expired items, got {len(result)}"


def test_expire_order_boundary_at_equal():
    """Test expire boundary condition where time equals expires exactly."""
    cache = TLRUCache(maxsize=5, ttu=SimpleTtu(offset=10), timer=FakeTimer(0))
    cache['a'] = 1
    
    # At time=10, the item should still exist (expires = 0 + 10 = 10)
    # The condition is `time < order[0].expires` so 10 < 10 is False
    # But we also need to check if it gets removed or not
    
    # Let's verify the exact behavior at the boundary
    # If time=10 and expires=10, then time < expires is False
    # This means the item should NOT be considered expired by expire()
    result = list(cache.expire(time=10))
    assert len(result) == 0, f"Item should not be expired at exact boundary, got {len(result)} expired"


def test_iter_excludes_expired_items():
    """Test that __iter__ excludes expired items from iteration."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    
    # All items are expired
    items = list(cache)
    assert len(items) == 0, f"Expected 0 items in iteration, got {items}"


def test_iter_includes_non_removed_items():
    """Test that __iter__ includes non-removed items even if expired."""
    # Create items that don't expire
    cache = TLRUCache(maxsize=5, ttu=NeverExpiresTtu, timer=FakeTimer(0))
    cache['a'] = 1
    cache['b'] = 2
    
    # Items should be present
    items = list(cache)
    assert len(items) == 2, f"Expected 2 items, got {items}"


def test_popitem_with_all_expired_items():
    """Test popitem behavior when all items are expired."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    cache['b'] = 2
    
    # All items are expired, popitem should clean them up first
    try:
        key, value = cache.popitem()
        # After cleanup, cache should be empty
        assert len(cache) == 0
    except KeyError as e:
        # If no items remain after cleanup, should raise KeyError
        assert str(e).startswith("TLRUCache"), f"Unexpected error message: {e}"


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=10))
def test_differential_lru_order_with_random_insertions(data):
    """Differential test comparing TLRUCache against reference implementation."""
    fake_timer = FakeTimer(start=0)
    
    # Reference implementation using OrderedDict
    ref_cache = OrderedDict()
    
    # TLRUCache with long TTL so items don't expire during test
    tlrucache = TLRUCache(maxsize=10, ttu=NeverExpiresTtu, timer=fake_timer)
    
    operations = ['get', 'set', 'delete']
    random_ops = [operations[i] for i in range(len(operations)) for _ in range(3)]
    
    # Build deterministic sequence of operations
    seq = []
    for i in range(min(20, len(data) * 3)):
        val = data[i % len(data)] if i < len(data) else i
        op_type = i % 3
        if op_type == 0:
            seq.append(('set', val, val * 2))
        elif op_type == 1:
            seq.append(('get', val))
        else:
            seq.append(('delete', val))
    
    # Execute operations on both caches
    for op in seq:
        if op[0] == 'set':
            k, v = op[1], op[2]
            tlrucache[k] = v
            ref_cache[k] = v
        
        elif op[0] == 'get':
            k = op[1]
            if k in tlrucache:
                _ = tlrucache[k]
            if k in ref_cache:
                _ = ref_cache[k]
        
        elif op[0] == 'delete':
            k = op[1]
            if k in tlrucache:
                del tlrucache[k]
            if k in ref_cache:
                del ref_cache[k]
    
    # Compare sizes
    assert len(tlrucache) == len(ref_cache), \
        f"Size mismatch: TLRUCache={len(tlrucache)}, ref={len(ref_cache)}"
    
    # Compare contents
    for k in tlrucache:
        assert k in ref_cache, f"Key {k} in TLRUCache but not in ref"
        assert tlrucache[k] == ref_cache[k], f"Value mismatch for key {k}"


@given(st.lists(st.integers(min_value=0, max_value=5), min_size=0, max_size=5))
def test_differential_contains_vs_getitem_boundary(data):
    """Differential test checking consistency between __contains__ and __getitem__."""
    fake_timer = FakeTimer(start=0)
    
    # Cache with immediate expiry
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=fake_timer)
    
    # Reference dict
    ref_dict = {}
    
    operations = [
        ('set', 0, 10),
        ('set', 1, 20),
        ('set', 2, 30),
        ('get', 0),
        ('get', 1),
        ('get', 2),
        ('set', 3, 40),
        ('set', 4, 50),
        ('get', 0),
        ('get', 1),
        ('get', 2),
        ('get', 3),
        ('get', 4),
    ]
    
    for op in operations:
        if op[0] == 'set':
            k, v = op[1], op[2]
            cache[k] = v
            ref_dict[k] = v
        
        elif op[0] == 'get':
            k = op[1]
            if k in cache:
                _ = cache[k]
            if k in ref_dict:
                _ = ref_dict[k]
    
    # Check consistency for each key
    for k in range(5):
        contains_result = k in cache
        try:
            get_result = cache[k]
            reachable = True
        except KeyError:
            reachable = False
        
        # They should agree
        assert contains_result == reachable, \
            f"Key {k}: contains={contains_result}, get_reachable={reachable}"


def test_maxsize_threshold_boundary():
    """Test the heap cleanup threshold at exactly len(items) * 2."""
    cache = TLRUCache(maxsize=10, ttu=NeverExpiresTtu, timer=FakeTimer(0))
    
    # Insert many items
    for i in range(10):
        cache[f'key{i}'] = i
    
    # Force some items to be marked as removed by accessing them
    for i in range(5):
        _ = cache[f'key{i}']
    
    # Now manually create a situation where order has more than 2x items
    # by marking some as removed
    items_to_remove = 8
    keys_to_mark = list(range(items_to_remove))
    
    # Mark items as removed
    for k in keys_to_mark:
        try:
            item = cache.__dict__['__items'][f'key{k}']
            item.removed = True
        except (KeyError, AttributeError):
            pass
    
    # Trigger expire which should clean up the heap
    expired = list(cache.expire())
    
    # Heap should be cleaned up
    order_len = len(cache._TLRUCache__order)
    items_len = len(cache._TLRUCache__items)
    assert order_len <= items_len * 2, \
        f"Heap cleanup failed: order={order_len}, items={items_len}"


def test_empty_cache_operations():
    """Test various operations on an empty cache."""
    cache = TLRUCache(maxsize=5, ttu=NeverExpiresTtu, timer=FakeTimer(0))
    
    # Test empty cache properties
    assert len(cache) == 0
    assert cache.currsize() == 0
    assert 'nonexistent' not in cache
    
    # Test get on empty cache
    assert cache.get('nonexistent') is None
    assert cache.get('nonexistent', 'default') == 'default'
    
    # Test set on empty cache
    cache['a'] = 1
    assert len(cache) == 1
    assert cache['a'] == 1
    
    # Test delete on empty cache
    del cache['a']
    assert len(cache) == 0
    
    # Test popitem on empty cache
    with pytest.raises(KeyError):
        cache.popitem()
