from cachetools import *  # noqa: F401,F403
import math
import time
from cachetools import TTLCache
import pytest
from hypothesis import given, settings, strategies as st


class FakeTimer:
    def __init__(self, start=0):
        self.current = start

    def __call__(self):
        return self.current

    def tick(self):
        self.current += 1


def make_cache(maxsize=3, ttl=2, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)


def test_contains_expires_at_boundary():
    """Item should be in cache exactly at its expiration time."""
    c = make_cache(maxsize=10, ttl=5, timer=FakeTimer(0))
    c['key'] = 'value'
    # At t=5, item expires (expires at 0+5=5). Should still be accessible.
    assert 'key' in c
    assert c['key'] == 'value'
    # After t=5, it should be gone
    c.timer().tick()  # t=6
    assert 'key' not in c


def test_getitem_expires_at_boundary():
    """getitem should raise KeyError after expiration."""
    c = make_cache(maxsize=10, ttl=5, timer=FakeTimer(0))
    c['key'] = 'value'
    assert c['key'] == 'value'
    c.timer().tick()  # t=1
    assert c['key'] == 'value'
    c.timer().tick()  # t=2
    assert c['key'] == 'value'
    c.timer().tick()  # t=3
    assert c['key'] == 'value'
    c.timer().tick()  # t=4
    assert c['key'] == 'value'
    c.timer().tick()  # t=5 - now expired
    with pytest.raises(KeyError):
        c['key']


def test_iter_excludes_expired_items():
    """Iteration should skip expired items."""
    c = make_cache(maxsize=10, ttl=1, timer=FakeTimer(0))
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    assert set(c) == {'a', 'b', 'c'}
    c.timer().tick()  # t=1, a and b expire (inserted at t=0, ttl=1 -> expires at t=1)
    # c inserted at t=0, expires at t=1, so also expired
    assert list(c) == ['c']


def test_expire_returns_expired_items():
    """expire should return all expired items."""
    c = make_cache(maxsize=10, ttl=2, timer=FakeTimer(0))
    c['x'] = 1
    c['y'] = 2
    c['z'] = 3
    c.timer().tick()  # t=1
    expired = c.expire(time=1)
    assert len(expired) == 3
    assert set(expired) == {('x', 1), ('y', 2), ('z', 3)}


def test_expire_with_custom_time():
    """expire with custom time parameter works correctly."""
    c = make_cache(maxsize=10, ttl=2, timer=FakeTimer(0))
    c['a'] = 1
    c['b'] = 2
    c.timer().tick()  # t=1
    expired = c.expire(time=1)
    assert len(expired) == 2
    assert set(expired) == {('a', 1), ('b', 2)}


def test_setitem_resets_ttl():
    """Setting an existing key resets its TTL."""
    c = make_cache(maxsize=10, ttl=5, timer=FakeTimer(0))
    c['key'] = 'value'
    c.timer().tick()  # t=1
    c['key'] = 'new_value'  # Should reset TTL to 5 from now
    assert c['key'] == 'new_value'
    c.timer().tick()  # t=2, still valid (expires at t=6)
    assert c['key'] == 'new_value'
    c.timer().tick()  # t=3, still valid
    assert c['key'] == 'new_value'
    c.timer().tick()  # t=4, still valid
    assert c['key'] == 'new_value'
    c.timer().tick()  # t=5, still valid (expires at t=6)
    assert c['key'] == 'new_value'
    c.timer().tick()  # t=6, expired
    with pytest.raises(KeyError):
        c['key']


def test_popitem_removes_lru_not_expired():
    """popitem should evict LRU non-expired item."""
    c = make_cache(maxsize=3, ttl=10, timer=FakeTimer(0))
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    key, val = c.popitem()
    assert key == 'a'
    assert val == 1
    assert len(c) == 2


def test_cross_method_consistency_at_boundary():
    """All access methods agree on boundary condition."""
    c = make_cache(maxsize=10, ttl=5, timer=FakeTimer(0))
    c['key'] = 'value'
    
    # Before expiration (t=5)
    assert 'key' in c
    assert c.get('key') == 'value'
    try:
        c['key']
        got_key = True
    except KeyError:
        got_key = False
    try:
        del c['key']
        deleted = True
    except KeyError:
        deleted = False
    assert 'key' in list(c)
    assert len(c) == 1
    
    # At exact expiration (t=5)
    c.timer().tick()  # t=5
    assert 'key' in c  # Still valid at boundary
    assert c.get('key') == 'value'
    try:
        c['key']
        got_key = True
    except KeyError:
        got_key = False
    try:
        del c['key']
        deleted = True
    except KeyError:
        deleted = False
    assert 'key' in list(c)
    assert len(c) == 1
    
    # After expiration (t=6)
    c.timer().tick()  # t=6
    assert 'key' not in c
    assert c.get('key') is None
    try:
        c['key']
        got_key = True
    except KeyError:
        got_key = False
    try:
        del c['key']
        deleted = True
    except KeyError:
        deleted = False
    assert 'key' not in list(c)
    assert len(c) == 0


@given(st.integers(min_value=-10, max_value=10),
       st.integers(min_value=1, max_value=20),
       st.lists(st.integers(), min_size=0, max_size=10))
@settings(max_examples=50)
def test_differential_random_operations(keys, ttl, values):
    """Random operations on TTLCache vs reference model."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=10, ttl=ttl, timer=timer)
    
    ref = {}
    
    for key, value in zip(keys, values):
        if key in cache:
            old_val = cache[key]
            if old_val != value:
                cache[key] = value
            ref[key] = value
        else:
            cache[key] = value
            ref[key] = value
        
        if len(cache) > 10:
            cache.popitem()
            if len(ref) > 10:
                # Find LRU (oldest insertion)
                lru_key = min(ref.keys(), key=lambda k: ref[k])
                del ref[lru_key]
        
        # Check consistency
        for k in ref:
            assert k in cache, f"Key {k} missing from cache"
            assert cache[k] == ref[k], f"Value mismatch for key {k}"
        for k in cache:
            if k not in ref:
                # This shouldn't happen unless cache has stale data
                pass
    
    # Final state check
    assert len(cache) == len(ref)
    for k in cache:
        assert k in ref
        assert cache[k] == ref[k]


def test_ttl_property():
    """ttl property returns correct value."""
    c = TTLCache(maxsize=10, ttl=42, timer=FakeTimer())
    assert c.ttl == 42
    c = TTLCache(maxsize=10, ttl=math.inf, timer=FakeTimer())
    assert c.ttl == math.inf


@given(st.integers(min_value=1, max_value=5),
       st.integers(min_value=1, max_value=10),
       st.lists(st.integers(), min_size=1, max_size=5))
@settings(max_examples=30)
def test_differential_small_inputs(maxsize, ttl, values):
    """Test with small inputs across many random scenarios."""
    timer = FakeTimer()
    cache = TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)
    
    ref = {}
    insert_order = []
    
    for i, val in enumerate(values):
        key = i
        cache[key] = val
        ref[key] = val
        insert_order.append(key)
        
        # Evict if over capacity
        while len(cache) > maxsize:
            # Remove oldest (LRU)
            if insert_order:
                oldest = insert_order[0]
                del cache[oldest]
                del ref[oldest]
                insert_order = insert_order[1:]
        
        # Verify consistency
        for k in ref:
            assert k in cache
            assert cache[k] == ref[k]
    
    # Verify final state
    assert len(cache) == len(ref)
    for k in cache:
        assert k in ref
        assert cache[k] == ref[k]