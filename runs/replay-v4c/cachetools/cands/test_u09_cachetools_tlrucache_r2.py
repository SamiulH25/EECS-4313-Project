from cachetools import *  # noqa: F401,F403
import math
import pytest
from hypothesis import given, settings, strategies as st

from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start_time=0):
        self._time = start_time

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

    def set_time(self, t):
        self._time = t


def default_ttu(_key, _value, _time):
    """Returns infinity - items never expire."""
    return float('inf')


def finite_ttu(_key, _value, _time):
    """Returns time + 1 - items expire after 1 tick."""
    return _time + 1


def instant_ttu(_key, _value, _time):
    """Returns same time - items are instantly expired."""
    return _time


def test_expire_with_explicit_time_removes_expired():
    """Test that expire(time) removes items expired by the given time."""
    timer = FakeTimer()
    cache = TLRUCache(maxsize=10, ttu=finite_ttu, timer=timer)
    
    # Insert item that expires at time 5
    cache[1] = "one"
    assert len(cache) == 1
    
    # Advance time to 6 (past expiry)
    timer.set_time(6)
    
    # Expire should remove the item
    expired = list(cache.expire(6))
    assert len(expired) == 1
    assert expired[0][0] == 1
    assert len(cache) == 0


def test_expire_without_time_uses_current_timer():
    """Test that expire(None) uses current timer value."""
    timer = FakeTimer(start_time=10)
    cache = TLRUCache(maxsize=10, ttu=finite_ttu, timer=timer)
    
    # Insert item that expires at time 11
    cache[1] = "one"
    assert len(cache) == 1
    
    # Current time is 10, item not yet expired
    timer.set_time(10)
    expired = list(cache.expire(None))
    assert len(expired) == 0
    assert len(cache) == 1
    
    # Advance time to 12, now expired
    timer.set_time(12)
    expired = list(cache.expire(None))
    assert len(expired) == 1
    assert expired[0][0] == 1
    assert len(cache) == 0


def test_setitem_expiration_boundary_exact_time_not_skipped():
    """Item with ttl exactly equal to current time should be inserted."""
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=10, ttu=instant_ttu, timer=timer)
    
    # Item expires at time 0 (same as insertion time)
    # Based on docs, expiration time must be comparable against later results
    # and <= means item is still valid
    cache[1] = "one"
    # If the bug skips items where time <= expires, this would fail
    # The correct behavior is to insert it since 0 <= 0 is True
    assert 1 in cache


def test_contains_and_getitem_consistency_at_expiry_boundary():
    """k in c and c[k] should agree at exact expiry boundary."""
    timer = FakeTimer(start_time=10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=timer)
    
    # Insert item that expires at time 10
    cache[1] = "one"
    
    # At time 10, item should be present (expires == current time, so not expired)
    assert 1 in cache
    assert cache[1] == "one"
    
    # Advance time to 11, item now expired
    timer.set_time(11)
    assert 1 not in cache
    with pytest.raises(KeyError):
        cache[1]


def test_iter_excludes_expired_items_at_boundary():
    """Iteration should exclude items that have expired."""
    timer = FakeTimer(start_time=10)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t, timer=timer)
    
    # Insert items expiring at time 10 and 12
    cache[1] = "one"   # expires at 10
    cache[2] = "two"   # expires at 12
    
    # At time 10, both items are in cache (not yet expired)
    items = list(iter(cache))
    assert set(items) == {1, 2}
    
    # Advance time to 11, item 1 is now expired
    timer.set_time(11)
    items = list(iter(cache))
    assert set(items) == {2}


def test_popitem_respects_lru_order_after_expiration():
    """popitem should evict least recently used non-expired item."""
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=3, ttu=finite_ttu, timer=timer)
    
    # Insert items with different expiration times
    cache[1] = "one"   # expires at 1
    cache[2] = "two"   # expires at 2
    cache[3] = "three" # expires at 3
    
    # All items currently valid
    assert len(cache) == 3
    
    # Advance time past all expirations
    timer.set_time(4)
    
    # popitem should raise KeyError for empty cache after expiration cleanup
    with pytest.raises(KeyError):
        cache.popitem()


def test_large_sequence_stress_reference_model():
    """Stress test comparing TLRUCache against a reference model."""
    from collections import OrderedDict
    
    @pytest.mark.parametrize("maxsize", [1, 5, 10])
    @pytest.mark.parametrize("ttu_func", [default_ttu, finite_ttu])
    def run_test(maxsize, ttu_func):
        timer = FakeTimer(start_time=0)
        
        class RefCache:
            def __init__(self, maxsize, ttu_func, timer):
                self.maxsize = maxsize
                self.ttu_func = ttu_func
                self.timer = timer
                self.items = OrderedDict()
                self.order = []
            
            def __setitem__(self, key, value):
                with self.timer:
                    expires = self.ttu_func(key, value, self.timer())
                    if expires < self.timer():
                        return
                    self.items[key] = {'value': value, 'expires': expires, 'removed': False}
                    self.order.append(key)
                    while len(self.items) > self.maxsize:
                        oldest_key = next(iter(self.items))
                        del self.items[oldest_key]
                        self.order.remove(oldest_key)
            
            def __getitem__(self, key):
                if key in self.items and self.items[key]['expires'] >= self.timer():
                    self.items[key]['removed'] = False
                    return self.items[key]['value']
                raise KeyError(key)
            
            def __contains__(self, key):
                return key in self.items and self.items[key]['expires'] >= self.timer()
            
            def __delitem__(self, key):
                if key in self.items:
                    del self.items[key]
                    self.order.remove(key)
                else:
                    raise KeyError(key)
            
            def __iter__(self):
                for key in self.order:
                    if key in self.items and not self.items[key].get('removed', False) and self.items[key]['expires'] >= self.timer():
                        yield key
            
            def __len__(self):
                return len([k for k in self.order if k in self.items and self.items[k]['expires'] >= self.timer()])
        
        cache = TLRUCache(maxsize=maxsize, ttu=ttu_func, timer=timer)
        ref = RefCache(maxsize, ttu_func, timer)
        
        operations = [
            ('set', lambda c, t: (t % 10, f"value_{t % 10}")),
            ('get', lambda c, t: (t % 10, None)),
            ('delete', lambda c, t: (t % 10, None)),
        ]
        
        for op_idx in range(50):
            op_type = operations[op_idx % len(operations)]
            key, _ = op_type(cache, timer)
            
            if op_type[0] == 'set':
                cache[key] = f"value_{key}"
                ref[key] = f"value_{key}"
            elif op_type[0] == 'get':
                try:
                    cache[key]
                    ref[key]
                except KeyError:
                    pass
            elif op_type[0] == 'delete':
                try:
                    del cache[key]
                    del ref[key]
                except KeyError:
                    pass
            
            # Check consistency
            cache_keys = set(cache)
            ref_keys = set(ref)
            assert cache_keys == ref_keys, f"At step {op_idx}: cache keys {cache_keys} != ref keys {ref_keys}"
            
            # Check lengths match
            assert len(cache) == len(ref), f"At step {op_idx}: len(cache)={len(cache)} != len(ref)={len(ref)}"
    
    run_test()


def test_differential_random_operations():
    """Randomized differential test between TLRUCache and reference."""
    from random import randint, choice
    
    @given(st.integers(min_value=-5, max_value=5).flatmap(lambda x: st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=20)))
    @settings(max_examples=50)
    def test_random_ops(values):
        timer = FakeTimer(start_time=0)
        maxsize = 5
        
        cache = TLRUCache(maxsize=maxsize, ttu=lambda k, v, t: t + randint(1, 10), timer=timer)
        
        ref_items = {}
        ref_order = []
        
        for val in values:
            key = val
            timer.tick()
            
            # Set item
            cache[key] = val
            expires = timer() + randint(1, 10)
            ref_items[key] = {'value': val, 'expires': expires}
            ref_order.append(key)
            
            # Evict old items from ref
            while len(ref_items) > maxsize:
                oldest = ref_order.pop(0)
                if oldest in ref_items:
                    del ref_items[oldest]
            
            # Check contains
            for k in range(-5, 6):
                in_cache = k in cache
                in_ref = k in ref_items and ref_items[k]['expires'] >= timer()
                assert in_cache == in_ref, f"Contains mismatch for key {k}"
            
            # Check length
            cache_len = len(cache)
            ref_len = len(ref_items)
            assert cache_len == ref_len, f"Length mismatch: cache={cache_len}, ref={ref_len}"
            
            # Check iteration
            cache_iter = set(cache)
            ref_iter = set(k for k in ref_items if ref_items[k]['expires'] >= timer())
            assert cache_iter == ref_iter, f"Iteration mismatch: {cache_iter} vs {ref_iter}"
    
    test_random_ops()


def test_clear_vs_expire_behavior():
    """Test that clear() and expire() behave differently as documented."""
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 100, timer=timer)
    
    # Insert items
    for i in range(5):
        cache[i] = i
    
    # Clear should remove all items immediately
    cache.clear()
    assert len(cache) == 0
    assert list(iter(cache)) == []
    
    # Re-insert and test expire
    for i in range(3):
        cache[i] = i
    
    # expire() should only remove expired items
    expired = list(cache.expire(0))
    assert len(expired) == 0
    assert len(cache) == 3


def test_maxsize_zero_edge_case():
    """Test behavior with maxsize=0."""
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=0, ttu=default_ttu, timer=timer)
    
    assert len(cache) == 0
    
    # Setting an item should either not work or evict immediately
    with pytest.raises(Exception):
        cache[1] = "one"
    
    assert len(cache) == 0


def test_ttl_cache_comparison_reference():
    """Compare TLRUCache behavior with a simple TTL-based reference."""
    from collections import OrderedDict
    
    class SimpleTTLCache:
        def __init__(self, maxsize, timer):
            self.maxsize = maxsize
            self.timer = timer
            self.items = OrderedDict()
            self.order = []
        
        def __setitem__(self, key, value):
            expires = self.timer() + 1
            self.items[key] = {'value': value, 'expires': expires}
            self.order.append(key)
            while len(self.items) > self.maxsize:
                oldest = next(iter(self.items))
                del self.items[oldest]
                self.order.remove(oldest)
        
        def __getitem__(self, key):
            if key in self.items and self.items[key]['expires'] >= self.timer():
                return self.items[key]['value']
            raise KeyError(key)
        
        def __contains__(self, key):
            return key in self.items and self.items[key]['expires'] >= self.timer()
        
        def __delitem__(self, key):
            if key in self.items:
                del self.items[key]
                self.order.remove(key)
            else:
                raise KeyError(key)
        
        def __iter__(self):
            for key in self.order:
                if key in self.items and self.items[key]['expires'] >= self.timer():
                    yield key
        
        def __len__(self):
            return len([k for k in self.order if k in self.items and self.items[k]['expires'] >= self.timer()])
    
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 1, timer=timer)
    ref = SimpleTTLCache(maxsize=3, timer=timer)
    
    # Perform same sequence of operations
    ops = [('a', 'A'), ('b', 'B'), ('c', 'C'), ('d', 'D')]
    
    for key, value in ops:
        cache[key] = value
        ref[key] = value
    
    # Check state matches
    assert len(cache) == len(ref)
    assert set(cache) == set(ref)
    for k in cache:
        assert cache[k] == ref[k]
    
    # Advance time
    timer.set_time(2)
    
    # Both should be empty now
    assert len(cache) == 0
    assert len(ref) == 0
    assert list(iter(cache)) == []
    assert list(iter(ref)) == []


def test_expire_returns_correct_pairs():
    """Test that expire returns (key, value) pairs correctly."""
    timer = FakeTimer(start_time=0)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1, timer=timer)
    
    # Insert items
    cache['x'] = 'X'
    cache['y'] = 'Y'
    cache['z'] = 'Z'
    
    # Advance time past all expirations
    timer.set_time(2)
    
    # Expire should return all items
    expired = list(cache.expire(2))
    assert len(expired) == 3
    
    # Verify format and content
    keys = [pair[0] for pair in expired]
    assert set(keys) == {'x', 'y', 'z'}
    
    # Verify values are correct
    values = {pair[0]: pair[1] for pair in expired}
    assert values == {'x': 'X', 'y': 'Y', 'z': 'Z'}
    
    # Cache should be empty after expire
    assert len(cache) == 0
