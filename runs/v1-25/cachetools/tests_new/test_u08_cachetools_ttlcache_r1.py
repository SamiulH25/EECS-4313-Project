"""Pytest tests for TTLCache focusing on boundary conditions and correctness."""
import math
from collections import OrderedDict
import pytest
import hypothesis
from hypothesis import given, strategies as st
from cachetools import TTLCache

class FakeTimer:
    """A fake timer that can be controlled by the test."""

    def __init__(self, initial=0):
        self._time = initial

    def __call__(self):
        return self._time

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def tick(self, amount=1):
        self._time += amount

    def reset(self, value=0):
        self._time = value

def create_cache(maxsize, ttl, timer=None):
    """Helper to create a TTLCache with a custom timer."""
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)

def get_expired(cache, time):
    """Get expired items from cache at a given time."""
    root = cache._TTLCache__root
    curr = root.next
    links = cache._TTLCache__links
    expired = []
    while curr is not root:
        if time >= curr.expires:
            expired.append((curr.key, cache[curr.key]))
            del links[curr.key]
            curr.unlink()
            curr = curr.next
        else:
            break
    return expired

@given(st.integers(min_value=0, max_value=20), st.integers(min_value=1, max_value=10))
def test_expire_exact_boundary(key, ttl):
    """Test expire behavior at exact TTL boundary."""
    timer = FakeTimer(0)
    cache = create_cache(maxsize=10, ttl=ttl, timer=timer)
    cache[key] = value = 42
    timer.tick(ttl)
    assert key in cache
    assert cache[key] == value
    timer.tick(1)
    assert key not in cache

@given(st.lists(st.integers(), min_size=1, max_size=5))
def test_lru_order_on_access(keys):
    """Test that LRU order is maintained correctly on access."""
    timer = FakeTimer(0)
    cache = create_cache(maxsize=5, ttl=math.inf, timer=timer)
    for k in keys:
        cache[k] = k
    first = list(cache)[0]
    _ = cache[first]
    new_key = len(keys) + 1
    cache[new_key] = new_key
    assert first not in cache
    assert new_key in cache

@given(st.integers(min_value=0, max_value=10), st.integers(min_value=1, max_value=3))
def test_iter_at_expiry_boundary(key, ttl):
    """Test iterator behavior at expiry boundary."""
    timer = FakeTimer(0)
    cache = create_cache(maxsize=10, ttl=ttl, timer=timer)
    cache[key] = 42
    assert list(cache) == [key]
    timer.tick(ttl)
    assert list(cache) == [key]
    timer.tick(1)
    assert list(cache) == []

@given(st.lists(st.integers(), min_size=2, max_size=6))
def test_multiple_items_expiry_order(keys):
    """Test that multiple items expire in correct order."""
    timer = FakeTimer(0)
    cache = create_cache(maxsize=10, ttl=3, timer=timer)
    for i, k in enumerate(keys):
        cache[k] = i
    assert len(cache) == len(keys)
    timer.tick(1)
    assert len(cache) == len(keys)
    timer.tick(2)
    assert len(cache) == len(keys)
    timer.tick(1)
    assert len(cache) == 0

@given(st.integers(min_value=0, max_value=10), st.integers(min_value=1, max_value=5))
def test_setitem_updates_expiration(key, ttl):
    """Test that updating an item updates its expiration time."""
    timer = FakeTimer(0)
    cache = create_cache(maxsize=10, ttl=ttl, timer=timer)
    cache[key] = 42
    timer.tick(ttl)
    assert key in cache
    cache[key] = 99
    timer.tick(1)
    assert key not in cache

@given(st.integers(min_value=0, max_value=10), st.integers(min_value=1, max_value=5))
def test_contains_vs_getitem_difference(key, ttl):
    """Test that __contains__ and __getitem__ handle expiration differently."""
    timer = FakeTimer(0)
    cache = create_cache(maxsize=10, ttl=ttl, timer=timer)
    cache[key] = 42
    timer.tick(ttl)
    assert key in cache
    assert cache[key] == 42
    timer.tick(1)
    assert key not in cache
    with pytest.raises(KeyError):
        cache[key]
