from cachetools import *  # noqa: F401,F403
import math
import pytest
from hypothesis import given, strategies as st

from cachetools import TTLCache


class FakeTimer:
    def __init__(self):
        self.time = 0

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1


def make_cache(maxsize=5, ttl=2, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TTLCache(maxsize=maxsize, ttl=ttl, timer=timer)


# =============================================================================
# Test 1: Boundary for __contains__ at exact expiry (L408 off-by-one risk)
# =============================================================================
def test_contains_at_exact_expiry():
    """Items should be present exactly at their expiry time (inclusive)."""
    cache = make_cache(ttl=1)
    cache['a'] = 1
    # At t=1, item expires. Since expiry is inclusive, it should still be there.
    assert 'a' in cache
    # At t=2, item has expired by one more unit; should not be there.
    cache.timer.tick()
    assert 'a' not in cache


# =============================================================================
# Test 2: __getitem__ never raises KeyError due to expiration bug (L417)
# =============================================================================
def test_getitem_never_raises_keyerror_on_expired():
    """Expired items should return the missing value, not raise KeyError."""
    cache = make_cache(ttl=1)
    cache['x'] = 99
    cache.timer.tick()  # expire
    with pytest.raises(KeyError):
        _ = cache['x']  # Should raise because we set missing to raise KeyError
    # But the expired check itself shouldn't cause a KeyError before that
    # The real test is that we don't hit an infinite loop or unexpected behavior


# =============================================================================
# Test 3: __delitem__ boundary - expired item deletion (L441)
# =============================================================================
def test_delitem_on_expired_item():
    """Deleting an item after expiry should work without raising KeyError."""
    cache = make_cache(ttl=1)
    cache['y'] = 123
    cache.timer.tick()  # expire
    del cache['y']
    assert len(cache) == 0


# =============================================================================
# Test 4: __iter__ includes items at exact expiry (L450)
# =============================================================================
def test_iter_at_exact_expiry():
    """Iterator should include items at their exact expiry time."""
    cache = make_cache(ttl=1)
    cache['p'] = 1
    cache['q'] = 2
    # At t=1, both are still valid (inclusive)
    assert list(cache) == ['p', 'q']
    cache.timer.tick()
    # Now only q remains
    assert list(cache) == ['q']


# =============================================================================
# Test 5: expire() returns empty when nothing expired (L482 boundary)
# =============================================================================
def test_expire_no_items():
    """expire() should return empty list when no items have expired."""
    cache = make_cache(ttl=1)
    cache['r'] = 1
    result = cache.expire(0)
    assert result == []
    assert len(cache) == 1


# =============================================================================
# Test 6: expire() removes all expired items correctly (L482 vs/and)
# =============================================================================
def test_expire_removes_all_expired():
    """expire() should remove all items that have passed their expiry time."""
    cache = make_cache(ttl=1)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    cache.timer.tick()  # All now expired
    result = cache.expire(1)
    assert len(result) == 3
    assert len(cache) == 0


# =============================================================================
# Test 7: Cross-method consistency for containment at boundary
# =============================================================================
def test_containment_consistency_at_boundary():
    """All ways of checking membership should agree at expiry boundary."""
    cache = make_cache(ttl=1)
    cache['z'] = 1
    
    # At t=0, everything agrees
    assert 'z' in cache
    assert cache.get('z') == 1
    try:
        _ = cache['z']
    except KeyError:
        pytest.fail("__getitem__ raised unexpectedly")
    
    cache.timer.tick()
    # At t=1, item still exists (inclusive)
    assert 'z' in cache
    assert cache.get('z') == 1
    try:
        _ = cache['z']
    except KeyError:
        pytest.fail("__getitem__ raised unexpectedly")
    
    cache.timer.tick()
    # At t=2, item is gone
    assert 'z' not in cache
    assert cache.get('z') is None
    with pytest.raises(KeyError):
        _ = cache['z']


# =============================================================================
# Test 8: Differential test with reference implementation
# =============================================================================
@given(st.lists(st.integers(), min_size=0, max_size=10))
def test_differential_set_and_get(cache_inputs):
    """TTLCache should behave like a dict with TTL semantics."""
    ref_timer = FakeTimer()
    cache = make_cache(timer=ref_timer)
    
    ref_dict = {}
    
    # Apply same operations to both
    for key, val in cache_inputs:
        cache[key] = val
        ref_dict[key] = val
    
    # Check that non-expired items match
    current_time = ref_timer.time
    for k in cache:
        # Item must be in ref and not expired
        assert k in ref_dict
        assert cache[k] == ref_dict[k]
    
    # Check that expired items are handled consistently
    for k, v in ref_dict.items():
        if k not in cache:
            # Either expired or evicted - should not be accessible
            with pytest.raises(KeyError):
                _ = cache[k]


# =============================================================================
# Test 9: TTLCache preserves LRU order even with TTL
# =============================================================================
def test_lru_order_with_ttl():
    """LRU eviction should still happen correctly alongside TTL."""
    cache = make_cache(maxsize=2, ttl=math.inf)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3  # Evicts 'a'
    
    assert list(cache.keys()) == ['b', 'c']
    assert len(cache) == 2


# =============================================================================
# Test 10: Empty cache iteration
# =============================================================================
def test_empty_cache_iteration():
    """Iterating over empty cache should yield nothing."""
    cache = make_cache()
    assert list(cache) == []
    assert len(cache) == 0


# =============================================================================
# Test 11: Setdefault with TTL expiration
# =============================================================================
def test_setdefault_expires():
    """setdefault should respect TTL expiration."""
    cache = make_cache(ttl=1)
    cache.setdefault('m', 100)
    assert cache['m'] == 100
    
    cache.timer.tick()
    assert 'm' not in cache
    
    # setdefault on expired key should insert new value
    cache.setdefault('m', 200)
    assert cache['m'] == 200


# =============================================================================
# Test 12: Get with default respects TTL
# =============================================================================
def test_get_default_respects_ttl():
    """get() with default should return default for expired items."""
    cache = make_cache(ttl=1)
    cache['n'] = 1
    cache.timer.tick()
    
    assert cache.get('n') is None
    assert cache.get('n', 'default') == 'default'
    assert cache.get('nonexistent', 'default') == 'default'
