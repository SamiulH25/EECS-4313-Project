"""Pytest tests for TTLCache focusing on boundary conditions and correctness."""
from cachetools import *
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
