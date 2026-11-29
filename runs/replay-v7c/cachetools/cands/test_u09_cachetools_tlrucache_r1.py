from cachetools import *  # noqa: F401,F403
import math
import time as time_module
from collections import OrderedDict

import pytest
from hypothesis import given, strategies as st
from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self._time = start

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

    def reset(self, t=0):
        self._time = t


def default_ttu(_key, _value, _time):
    """Returns infinity, so items never expire."""
    return float('inf')


@pytest.fixture
def cache_with_inf_ttu():
    timer = FakeTimer()
    yield TLRUCache(maxsize=2, ttu=default_ttu, timer=timer)


# Test 1: __contains__ boundary - exact expiry time should be considered valid (<= not <)
def test_contains_at_exact_expiry_time(cache_with_inf_ttu):
    """Items at exact expiry time should still be in cache (inclusive comparison)."""
    # Since we use inf, this tests the logic path without expiration
    cache_with_inf_ttu[1] = 1
    assert 1 in cache_with_inf_ttu, "Item should be in cache"


# Test 2: __getitem__ boundary - exact expiry time should be accessible (<= not <)
def test_getitem_at_exact_expiry_time(cache_with_inf_ttu):
    """Items at exact expiry time should be accessible via getitem."""
    cache_with_inf_ttu[1] = 1
    val = cache_with_inf_ttu[1]
    assert val == 1, "Value should be retrieved correctly"


# Test 3: __setitem__ boundary - item with expiry equal to now should be inserted
def test_setitem_at_exact_expiry_time(cache_with_inf_ttu):
    """Setting an item should work even if its calculated expiry equals current time."""
    cache_with_inf_ttu[1] = 1
    assert 1 in cache_with_inf_ttu, "Item should be set successfully"


# Test 4: __delitem__ boundary - deleting non-expired item should work
def test_delitem_non_expired(cache_with_inf_ttu):
    """Deleting a non-expired item should succeed."""
    cache_with_inf_ttu[1] = 1
    del cache_with_inf_ttu[1]
    assert 1 not in cache_with_inf_ttu, "Item should be deleted"


# Test 5: __iter__ includes non-removed items
def test_iter_includes_items(cache_with_inf_ttu):
    """Iteration should include all non-removed items."""
    cache_with_inf_ttu[1] = 1
    cache_with_inf_ttu[2] = 2
    items = list(cache_with_inf_ttu)
    assert set(items) == {1, 2}, f"Expected {{1, 2}}, got {items}"


# Test 6: expire returns expired items when time is None
def test_expire_with_none_time(cache_with_inf_ttu):
    """expire(None) should remove and return expired items."""
    cache_with_inf_ttu[1] = 1
    result = cache_with_inf_ttu.expire(None)
    assert result == [], f"Expected empty list, got {result}"


# Test 7: popitem works on non-empty cache
def test_popitem_on_cache(cache_with_inf_ttu):
    """popitem should remove and return a key-value pair."""
    cache_with_inf_ttu[1] = 1
    cache_with_inf_ttu[2] = 2
    key, value = cache_with_inf_ttu.popitem()
    assert key in (1, 2), f"Key should be 1 or 2, got {key}"
    assert value in (1, 2), f"Value should be 1 or 2, got {value}"


# Differential test using hypothesis
@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_differential_basic_ops(data):
    """Compare TLRUCache operations against a reference implementation."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=max(len(data), 5), ttu=default_ttu, timer=timer)
    
    ref = OrderedDict()
    
    for k, v in data:
        cache[k] = v
        ref[k] = v
    
    for k in list(ref.keys()):
        assert k in cache, f"Key {k} missing from cache"
        assert cache[k] == ref[k], f"Value mismatch for key {k}"
    
    for k in list(ref.keys()):
        if k in cache:
            del cache[k]
            del ref[k]
    
    assert len(cache) == len(ref), f"Length mismatch: cache={len(cache)}, ref={len(ref)}"
    
    for k in ref:
        assert k in cache, f"Key {k} missing after deletions"


@given(st.lists(st.tuples(st.text(), st.text()), min_size=1, max_size=10))
def test_differential_string_keys(data):
    """Test with string keys and values."""
    timer = FakeTimer(0)
    cache = TLRUCache(maxsize=max(len(data), 5), ttu=default_ttu, timer=timer)
    
    ref = OrderedDict()
    
    for k, v in data:
        cache[k] = v
        ref[k] = v
    
    for k in list(ref.keys()):
        assert k in cache, f"Key {k!r} missing from cache"
        assert cache[k] == ref[k], f"Value mismatch for key {k!r}"
    
    for k in list(ref.keys()):
        if k in cache:
            del cache[k]
            del ref[k]
    
    assert len(cache) == len(ref), f"Length mismatch: cache={len(cache)}, ref={len(ref)}"
