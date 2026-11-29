"""Tests for TLRUCache expiration and ordering with focus on boundary conditions."""
from cachetools import *
import collections
import heapq
import random
from cachetools import TLRUCache

class FakeTimer:
    """Fake timer for testing with controlled time progression."""

    def __init__(self, start=0.0):
        self._time = start

    def __call__(self):
        return self._time

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def advance(self, delta):
        self._time += delta

class ReferenceTLRUCache:
    """Reference implementation for comparison testing."""

    def __init__(self, maxsize, ttu, timer, getsizeof=None):
        self.maxsize = maxsize
        self._items = collections.OrderedDict()
        self._order = []
        self._ttu = ttu
        self._timer = timer
        self._heap = []

    def _make_item(self, key, value, expires):

        class Item:

            def __init__(self, key, expires):
                self.key = key
                self.expires = expires
                self.removed = False

            def __lt__(self, other):
                return self.expires < other.expires
        return Item(key, expires)

    def __contains__(self, key):
        try:
            item = self._items[key]
        except KeyError:
            return False
        return self._timer() < item.expires

    def __getitem__(self, key):
        try:
            item = self._items[key]
        except KeyError:
            raise KeyError(key)
        if self._timer() >= item.expires:
            raise KeyError(key)
        return self._items[key].value

    def __setitem__(self, key, value):
        with self._timer as time:
            expires = self._ttu(key, value, time)
            if time >= expires:
                return
            self._expire(time)
            self._items[key] = item = self._make_item(key, expires)
            item.value = value
            heapq.heappush(self._heap, item)
            self._items.move_to_end(key)

    def __delitem__(self, key):
        with self._timer as time:
            if key not in self._items:
                raise KeyError(key)
            item = self._items.pop(key)
            if time >= item.expires:
                raise KeyError(key)
            item.removed = True
            heapq.heappop(self._heap)

    def __iter__(self):
        for key in self._items:
            item = self._items[key]
            if self._timer() < item.expires and (not item.removed):
                yield key

    def expire(self, time=None):
        if time is None:
            time = self._timer()
        order = self._heap
        while order and (order[0].removed or time >= order[0].expires):
            item = heapq.heappop(order)
            if not item.removed:
                value = self._items.pop(item.key).value
                del self._items[item.key]
                yield (item.key, value)

    def _expire(self, time):
        order = self._heap
        while order and (order[0].removed or time >= order[0].expires):
            item = heapq.heappop(order)
            if not item.removed:
                value = self._items.pop(item.key).value
                del self._items[item.key]

    def popitem(self):
        self._expire(self._timer())
        try:
            key = next(iter(self._items))
        except StopIteration:
            raise KeyError('TLRUCache is empty')
        return (key, self.pop(key))

    def pop(self, key, default=None):
        try:
            item = self._items.pop(key)
            if self._timer() >= item.expires:
                raise KeyError(key)
            item.removed = True
            heapq.heappop(self._heap)
            return item.value
        except KeyError:
            return default

    def get(self, key, default=None):
        try:
            item = self._items[key]
        except KeyError:
            return default
        if self._timer() >= item.expires:
            return default
        return self._items[key].value

    def setdefault(self, key, default=None):
        with self._timer as time:
            if key not in self._items:
                expires = self._ttu(key, default, time)
                if time >= expires:
                    return default
                self._items[key] = self._make_item(key, expires)
                item = self._items[key]
                item.value = default
                heapq.heappush(self._heap, item)
                self._items.move_to_end(key)
                return default
            else:
                item = self._items[key]
                if self._timer() >= item.expires:
                    self._expire(time)
                return self._items[key].value

    def clear(self):
        self._items.clear()
        self._heap.clear()

    def __len__(self):
        return len(self._items)

    def __repr__(self):
        return f'ReferenceTLRUCache({len(self._items)})'

def prop_contains_at_expiration_boundary(r):
    """Items should be accessible exactly at their expiration time (timer() == expires)."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        assert 'key' in cache, 'Item should be in cache at exact expiration time'
        assert cache['key'] == 'value', 'Item should be accessible at exact expiration time'

def prop_getitem_at_expiration_boundary(r):
    """__getitem__ should allow access at exact expiration time (timer() == expires)."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        assert cache['key'] == 'value', 'getitem should work at exact expiration time'

def prop_setitem_at_expiration_boundary(r):
    """__setitem__ should allow setting when time == expires (not skip)."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    timer = FakeTimer(1.0)
    with timer:
        cache['key'] = 'value'
    assert 'key' in cache, 'Item should be in cache when set at expiration boundary'

def prop_iter_at_expiration_boundary(r):
    """__iter__ should yield items at exact expiration time (time < expires is True at boundary)."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        keys = list(cache)
        assert 'key' in keys, 'Item should be yielded at exact expiration time'

def prop_delitem_at_expiration_boundary(r):
    """__delitem__ should work at exact expiration time (time <= expires)."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        try:
            del cache['key']
            assert True, 'delitem should succeed at exact expiration time'
        except KeyError:
            assert False, 'delitem should not raise at exact expiration time'

def prop_expire_at_expiration_boundary(r):
    """expire() should remove items at exact expiration time (time >= expires)."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        expired = list(cache.expire(timer()))
        assert len(expired) == 1, 'expire should remove item at exact expiration time'
        assert expired[0][0] == 'key', 'expire should return the expired item'

def prop_expire_heap_cleanup_threshold(r):
    """expire() should clean heap when len(order) > len(items) * 2."""
    cache = TLRUCache(maxsize=100, ttu=lambda k, v, t: t + 1000.0, timer=FakeTimer(0.0))
    for i in range(10):
        cache[f'key{i}'] = f'value{i}'
    for i in range(5):
        _ = cache[f'key{i}']
    timer = FakeTimer(1.0)
    with timer:
        expired = list(cache.expire(timer()))
        assert len(expired) == 0, 'expire should not remove valid items'

def prop_contains_agrees_with_getitem_at_boundary(r):
    """(k in cache) should equal (cache[k] succeeds) at expiration boundary."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        in_cache = 'key' in cache
        try:
            _ = cache['key']
            reachable = True
        except KeyError:
            reachable = False
        assert in_cache == reachable, f'contains and getitem disagree at boundary: in={in_cache}, reachable={reachable}'

def prop_contains_agrees_with_iter_at_boundary(r):
    """(k in cache) should equal (k in list(cache)) at expiration boundary."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        in_cache = 'key' in cache
        in_iter = 'key' in list(cache)
        assert in_cache == in_iter, f'contains and iter disagree at boundary: in_cache={in_cache}, in_iter={in_iter}'

def prop_setitem_then_contains_at_boundary(r):
    """After setitem at boundary, contains should reflect the stored value."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    timer = FakeTimer(1.0)
    with timer:
        cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        assert 'key' in cache, 'Should contain item set at boundary'

def prop_expire_returns_expired_items_only(r):
    """expire() should only return items that are actually expired."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 100.0, timer=FakeTimer(0.0))
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    timer = FakeTimer(50.0)
    with timer:
        expired = list(cache.expire(timer()))
        assert len(expired) == 0, 'expire should not return non-expired items'
    timer = FakeTimer(100.0)
    with timer:
        expired = list(cache.expire(timer()))
        assert len(expired) == 2, f'expire should return both items at 100s, got {len(expired)}'

def prop_popitem_after_expiration(r):
    """popitem() should work correctly after items have expired."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    timer = FakeTimer(1.0)
    with timer:
        cache.expire(timer())
    try:
        cache.popitem()
        assert False, 'popitem should raise KeyError on empty cache'
    except KeyError:
        pass

def prop_timer_default_argument(r):
    """Default timer=time.monotonic should work without errors."""
    cache = TLRUCache(maxsize=10)
    cache['key'] = 'value'
    assert cache['key'] == 'value'
    assert 'key' in cache
    del cache['key']
    assert 'key' not in cache

def prop_get_default_vs_contains_at_boundary(r):
    """get(key, default) should behave consistently with __contains__ at boundary."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        in_cache = 'key' in cache
        got_value = cache.get('key', 'default')
        assert in_cache == (got_value != 'default'), f'get and contains disagree: in={in_cache}, got={got_value}'

def prop_iter_order_preserved_after_expiration(r):
    """Iteration order should be preserved for non-expired items."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 100.0, timer=FakeTimer(0.0))
    for i in range(5):
        cache[f'key{i}'] = f'value{i}'
    timer = FakeTimer(1.0)
    with timer:
        keys = list(cache)
        assert keys == [f'key{i}' for i in range(5)], f'Order not preserved: {keys}'

def prop_maxsize_enforcement_with_expiration(r):
    """maxsize should be enforced even with expiration logic."""
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 1000.0, timer=FakeTimer(0.0))
    for i in range(5):
        cache[f'key{i}'] = f'value{i}'
    assert len(cache) == 3, f'maxsize violated: len={len(cache)}'

def prop_clear_restores_empty_state_after_expiration(r):
    """clear() should restore empty state even after items have expired."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        cache.expire(timer())
    cache.clear()
    assert len(cache) == 0, 'clear() should make cache empty'
    assert 'key' not in cache, 'key should not be in cache after clear'

def prop_lru_eviction_with_expiration(r):
    """LRU eviction should work correctly when items have different expiration times."""
    cache = TLRUCache(maxsize=3, ttu=lambda k, v, t: t + 100.0 if k.startswith('long') else t + 1.0, timer=FakeTimer(0.0))
    cache['long1'] = 'value1'
    cache['short1'] = 'value2'
    cache['long2'] = 'value3'
    _ = cache['short1']
    cache['new'] = 'value4'
    timer = FakeTimer(1.0)
    with timer:
        keys = list(cache)
        assert 'long1' not in keys, 'LRU eviction should remove long1 (oldest)'
        assert 'short1' in keys, 'short1 should still be in cache (recently accessed)'
        assert 'long2' in keys, 'long2 should still be in cache'
        assert 'new' in keys, 'new should be in cache'

def prop_setitem_expired_skipped_at_boundary(r):
    """__setitem__ should skip items that are already expired at the moment of set."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        cache['key2'] = 'value2'
    assert len(cache) == 2, f'Should have 2 items, got {len(cache)}'

def prop_expire_with_explicit_time_vs_default(r):
    """expire(time=X) should behave the same as expire() when timer() == X."""
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 1.0, timer=FakeTimer(0.0))
    cache['key'] = 'value'
    timer = FakeTimer(1.0)
    with timer:
        explicit_expired = list(cache.expire(1.0))
        default_expired = list(cache.expire())
        assert explicit_expired == default_expired, f'expire with explicit time differs from default: {explicit_expired} vs {default_expired}'

def test_prop_expire_at_expiration_boundary_seed1():
    prop_expire_at_expiration_boundary(random.Random(1))

def test_prop_expire_returns_expired_items_only_seed1():
    prop_expire_returns_expired_items_only(random.Random(1))

def test_prop_lru_eviction_with_expiration_seed0():
    prop_lru_eviction_with_expiration(random.Random(0))

def test_prop_lru_eviction_with_expiration_seed1():
    prop_lru_eviction_with_expiration(random.Random(1))
