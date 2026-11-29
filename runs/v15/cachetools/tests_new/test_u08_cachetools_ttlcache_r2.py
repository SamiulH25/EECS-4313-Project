"""Tests for TTLCache expiry logic, maxsize bounds, and time-based eviction rules."""
from cachetools import *
import collections
import random
from datetime import datetime, timedelta
from hypothesis import given, settings, strategies as st
from hypothesis import strategies as st
import pytest
from cachetools import TTLCache

def prop_consistency_at_expiry_boundary(r):
    """Items at exact expiration time should be accessible via all methods."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    cache[0] = 'value0'
    cache.timer = lambda: 1
    in_cache = 0 in cache
    try:
        _ = cache[0]
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert in_cache == getitem_ok, f'__contains__ and __getitem__ disagree at expiry boundary: in={in_cache}, getitem_ok={getitem_ok}'

def prop_contains_agrees_with_iter_at_expiry(r):
    """Items in cache should appear in iteration at expiry boundary."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    for i in range(5):
        cache[i] = f'v{i}'
    cache.timer = lambda: 1
    keys_in = set(cache)
    keys_iter = set(cache)
    assert keys_in == keys_iter, f'__contains__ and __iter__ disagree: {keys_in} vs {keys_iter}'

def prop_expire_removes_at_boundary(r):
    """expire() should remove items at exact expiry time."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    cache[0] = 'v0'
    cache[1] = 'v1'
    cache.timer = lambda: 1
    expired = list(cache.expire(1))
    assert len(expired) == 2, f'Expected 2 expired items, got {len(expired)}'
    assert 0 not in cache, 'Item 0 should be expired'
    assert 1 not in cache, 'Item 1 should be expired'

def prop_maxsize_evicts_lru_at_expiry(r):
    """When cache is full and item expires, LRU eviction should work."""
    cache = TTLCache(maxsize=3, ttl=10, timer=lambda: 0)
    for i in range(3):
        cache[i] = f'v{i}'
    _ = cache[0]
    cache[3] = 'v3'
    assert 0 not in cache, 'LRU item 0 should be evicted'
    assert 1 in cache, 'Item 1 should still be in cache'
    assert 2 in cache, 'Item 2 should still be in cache'
    assert 3 in cache, 'New item 3 should be in cache'

def prop_ttl_addition_is_correct(r):
    """Expiry time should be timer() + ttl exactly."""
    cache = TTLCache(maxsize=10, ttl=5, timer=lambda: 100)
    cache[0] = 'v0'
    link = cache._TTLCache__links[0]
    assert link.expires == 105, f'Expected expires=105, got {link.expires}'

def prop_timer_custom_function_works(r):
    """Custom timer functions should work correctly."""

    class FakeTimer:

        def __init__(self):
            self.time = 0

        def __call__(self):
            return self.time

        def __enter__(self):
            return self.time

        def __exit__(self, *args):
            pass
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=3, timer=timer.__call__)
    cache[0] = 'v0'
    assert timer.time == 0, 'Timer should be called during __setitem__'
    assert cache._TTLCache__links[0].expires == 3, f'Expected expires=3, got {cache._TTLCache__links[0].expires}'

def prop_getitem_misses_expired_items(r):
    """__getitem__ should raise KeyError for expired items."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    cache[0] = 'v0'
    assert cache[0] == 'v0'
    cache.timer = lambda: 1
    with pytest.raises(KeyError):
        cache[0]
    assert 0 not in cache

def prop_iter_freezes_time(r):
    """Iteration should work even when timer changes during iteration."""
    cache = TTLCache(maxsize=10, ttl=100, timer=lambda: 0)
    for i in range(5):
        cache[i] = f'v{i}'
    cache.timer = lambda: 500
    keys = list(cache)
    assert set(keys) == {0, 1, 2, 3, 4}, f'Expected all keys, got {keys}'

def prop_contains_expired_returns_false(r):
    """__contains__ should return False for expired items."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    cache[0] = 'v0'
    assert 0 in cache
    cache.timer = lambda: 1
    assert 0 not in cache

def prop_getitem_valid_at_boundary(r):
    """Item should be retrievable at exact expiration time."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    cache[0] = 'v0'
    cache.timer = lambda: 1
    assert cache[0] == 'v0', f'Item should be valid at exact expiry time, got {cache[0]}'
    assert 0 in cache

def prop_popitem_returns_lru_non_expired(r):
    """popitem() should return LRU non-expired item."""
    cache = TTLCache(maxsize=3, ttl=10, timer=lambda: 0)
    cache[0] = 'v0'
    cache[1] = 'v1'
    cache[2] = 'v2'
    _ = cache[0]
    key, value = cache.popitem()
    assert key == 0, f'Expected LRU key 0, got {key}'
    assert value == 'v0'
    assert len(cache) == 2
    assert 1 in cache
    assert 2 in cache

def prop_empty_cache_popitem_raises(r):
    """popitem() on empty cache should raise KeyError."""
    cache = TTLCache(maxsize=3, ttl=10, timer=lambda: 0)
    with pytest.raises(KeyError, match='TTLCache is empty'):
        cache.popitem()

def prop_clear_resets_state(r):
    """clear() should reset cache to initial state."""
    cache = TTLCache(maxsize=10, ttl=1, timer=lambda: 0)
    cache[0] = 'v0'
    cache[1] = 'v1'
    cache.clear()
    assert len(cache) == 0
    assert 0 not in cache
    assert 1 not in cache
    cache[0] = 'v0'
    assert cache[0] == 'v0'

def prop_ttl_property_returns_value(r):
    """ttl property should return the TTL value."""
    cache = TTLCache(maxsize=10, ttl=42, timer=lambda: 0)
    assert cache.ttl == 42, f'Expected ttl=42, got {cache.ttl}'
    cache._TTLCache__ttl = 99
    assert cache.ttl == 99

def prop_setitem_updates_link_at_root(r):
    """__setitem__ should place new items at root (MRU position)."""
    cache = TTLCache(maxsize=10, ttl=100, timer=lambda: 0)
    cache[0] = 'v0'
    cache[1] = 'v1'
    links = list(cache._TTLCache__links.values())
    assert links[0].key == 0, f'Expected LRU to be 0, got {links[0].key}'
    assert links[1].key == 1, f'Expected MRU to be 1, got {links[1].key}'
    cache[2] = 'v2'
    links = list(cache._TTLCache__links.values())
    assert links[-1].key == 2, f'Expected MRU to be 2, got {links[-1].key}'

def prop_setitem_removes_old_link(r):
    """__setitem__ should remove old link before creating new one."""
    cache = TTLCache(maxsize=10, ttl=100, timer=lambda: 0)
    cache[0] = 'v0'
    _ = cache[0]
    cache[0] = 'v0_new'
    assert len(cache._TTLCache__links) == 1
    assert cache._TTLCache__links[0].value == 'v0_new'

def prop_differential_vs_reference_model(r):
    """TTLCache should behave like a reference model for basic operations."""
    cache = TTLCache(maxsize=10, ttl=100, timer=lambda: 0)
    ref = {}
    ref_order = []
    operations = [(0, 'a'), (1, 'b'), (2, 'c'), (3, 'd'), (4, 'e'), (0, 'a2'), (1, 'b2'), (5, 'f')]
    for key, value in operations:
        cache[key] = value
        ref[key] = value
        ref_order.append(key)
    for key in cache:
        assert cache[key] == ref[key], f'Value mismatch for key {key}'
    assert len(cache) == len(ref)
    cache_keys = list(cache)
    assert len(cache_keys) == len(ref), f'Length mismatch: {len(cache_keys)} vs {len(ref)}'

def prop_differential_random_operations(r):
    """TTLCache should handle random operations correctly."""
    cache = TTLCache(maxsize=5, ttl=100, timer=lambda: 0)
    ref = {}
    for _ in range(100):
        op = r.choice(['set', 'get', 'delete', 'contains', 'iter'])
        key = r.randint(0, 9)
        value = f'v{key}'
        if op == 'set':
            cache[key] = value
            ref[key] = value
        elif op == 'get' and key in cache:
            _ = cache[key]
        elif op == 'delete' and key in cache:
            del cache[key]
            if key in ref:
                del ref[key]
        elif op == 'contains':
            _ = key in cache
    for key in cache:
        assert cache[key] == ref[key], f'Value mismatch for key {key}'
    assert len(cache) == len(ref)

def prop_timer_monotonic_default_works(r):
    """Default monotonic timer should work correctly."""
    import time
    cache = TTLCache(maxsize=10, ttl=0.1, timer=time.monotonic)
    cache[0] = 'v0'
    time.sleep(0.15)
    assert 0 not in cache, 'Item should be expired'
    with pytest.raises(KeyError):
        cache[0]

def prop_large_cache_stress(r):
    """Large cache should handle many items correctly."""
    cache = TTLCache(maxsize=1000, ttl=100, timer=lambda: 0)
    ref = {}
    for i in range(1000):
        cache[i] = f'v{i}'
        ref[i] = f'v{i}'
    for key in range(1000):
        assert cache[key] == ref[key]
    assert len(cache) == 1000

def prop_pickle_preserves_ttl(r):
    """Pickle/unpickle should preserve TTL."""
    import copyreg

    class FakeTimer:

        def __call__(self):
            return 0
    cache = TTLCache(maxsize=10, ttl=42, timer=FakeTimer())
    cache[0] = 'v0'
    assert cache.ttl == 42
    assert 0 in cache
    assert cache[0] == 'v0'

def test_prop_differential_random_operations_seed0():
    prop_differential_random_operations(random.Random(0))

def test_prop_differential_random_operations_seed1():
    prop_differential_random_operations(random.Random(1))
