from cachetools import *  # noqa: F401,F403
import math
import time
from collections import OrderedDict
from hypothesis import given, strategies as st

from cachetools import TLRUCache


class FakeTimer:
    def __init__(self, start=0):
        self.time = start
        self._start = start

    def tick(self):
        self.time += 1

    def __call__(self):
        return self.time

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def default_ttu(key, value, now):
    return math.inf


def make_tlru(maxsize=5, ttu=default_ttu, timer=None):
    if timer is None:
        timer = FakeTimer()
    return TLRUCache(maxsize=maxsize, ttu=ttu, timer=timer)


class TestTLRUBoundaryComparisons:
    def test_contains_boundary_equal_expires(self):
        """Test that item at exact expiration time is still considered present."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        # Item expires at 10 + 0 = 10
        assert 1 in cache
        cache.timer.tick()  # Now at 11
        assert 1 not in cache

    def test_getitem_boundary_equal_expires(self):
        """Test that getitem succeeds when timer equals expires."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        try:
            val = cache[1]
            assert val == "a"
        except KeyError:
            assert False, "Should not raise at equal boundary"
        cache.timer.tick()  # Now at 11
        with pytest.raises(KeyError):
            cache[1]

    def test_setitem_boundary_equal_expires(self):
        """Test that setitem accepts item when current time equals expires."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        # Should be able to insert item that expires at current time
        cache[1] = "a"
        assert 1 in cache
        assert cache[1] == "a"

    def test_delitem_boundary_equal_expires(self):
        """Test that delitem works when current time equals expires."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        del cache[1]
        assert 1 not in cache

    def test_iter_boundary_equal_expires(self):
        """Test iteration includes items at exact expiration time."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        cache[2] = "b"
        keys = list(cache)
        assert len(keys) == 2
        assert 1 in keys
        cache.timer.tick()  # Now at 11
        keys = list(cache)
        assert len(keys) == 1
        assert 1 not in keys


class TestContainsGetitemConsistency:
    def test_contains_agrees_with_getitem_at_boundary(self):
        """k in c should agree with c[k] succeeding or raising."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        cache.timer.tick()  # Expires at 11, now at 11
        
        try:
            cache[1]
            reachable = True
        except KeyError:
            reachable = False
        
        assert (1 in cache) == reachable

    def test_contains_agrees_with_iter_at_boundary(self):
        """k in c should agree with k in iter(c)."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        cache[2] = "b"
        
        assert (1 in cache) == (1 in list(cache))
        assert (2 in cache) == (2 in list(cache))
        
        cache.timer.tick()  # Now both expired
        assert (1 in cache) == (1 in list(cache))
        assert (2 in cache) == (2 in list(cache))


class TestExpireMethodBoundary:
    def test_expire_none_removes_expired(self):
        """expire(None) should remove all items expired by current time."""
        cache = make_tlru(maxsize=3, timer=FakeTimer(10))
        cache[1] = "a"  # expires at 10+0=10
        cache[2] = "b"  # expires at 10+0=10
        cache[3] = "c"  # expires at 10+0=10
        cache.timer.tick()  # Now at 11, all expired
        
        expired = list(cache.expire())
        assert len(expired) == 3
        for key, val in expired:
            assert val in ("a", "b", "c")

    def test_expire_with_explicit_time(self):
        """expire(time) should use explicit time parameter."""
        cache = make_tlru(maxsize=3, timer=FakeTimer(5))
        cache[1] = "a"  # expires at 5+0=5
        cache[2] = "b"  # expires at 5+0=5
        
        # At time 5, items are not expired yet
        expired = list(cache.expire(5))
        assert len(expired) == 0
        
        # At time 6, items are expired
        expired = list(cache.expire(6))
        assert len(expired) == 2

    def test_expire_order_preserved(self):
        """expire should return items in some consistent order."""
        cache = make_tlru(maxsize=3, timer=FakeTimer(10))
        cache[1] = "a"
        cache[2] = "b"
        cache[3] = "c"
        cache.timer.tick()  # All expired
        
        expired = list(cache.expire())
        assert len(expired) == 3


class TestPopitemBehavior:
    def test_popitem_empty_raises(self):
        """popitem on empty cache should raise KeyError."""
        cache = make_tlru(maxsize=1)
        cache.clear()
        with pytest.raises(KeyError) as excinfo:
            cache.popitem()
        assert "TLRUCache" in str(excinfo.value)

    def test_popitem_removes_item(self):
        """popitem should actually remove the item from cache."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"
        cache[2] = "b"
        
        key, val = cache.popitem()
        assert key in (1, 2)
        assert val in ("a", "b")
        assert len(cache) == 1

    def test_popitem_respects_expiry(self):
        """popitem should skip expired items first."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(10))
        cache[1] = "a"  # expires at 10
        cache[2] = "b"  # expires at 10
        cache.timer.tick()  # Now at 11, both expired
        cache[3] = "c"  # expires at 11+inf
        
        key, val = cache.popitem()
        assert key == 3
        assert val == "c"


class TestDifferentialWithReference:
    @given(st.integers(min_value=-10, max_value=10),
          st.lists(st.integers(), min_size=0, max_size=5))
    def test_consistent_len_and_items(self, seed, values):
        """Cache length and items should match reference dict behavior."""
        random.seed(seed)
        ref = {}
        cache = make_tlru(maxsize=5, timer=FakeTimer(100))
        
        for v in values:
            key = v
            ref[key] = v
            cache[key] = v
        
        assert len(cache) == len(ref)
        for k in ref:
            assert k in cache
            assert cache[k] == ref[k]

    @given(st.lists(st.integers(), min_size=0, max_size=5))
    def test_contains_and_getitem_consistent(self, values):
        """in operator and getitem should be consistent."""
        cache = make_tlru(maxsize=5, timer=FakeTimer(100))
        
        for v in values:
            cache[v] = v
        
        for k in values:
            if k in cache:
                assert cache[k] is not None
            else:
                with pytest.raises(KeyError):
                    cache[k]

    @given(st.lists(st.integers(), min_size=0, max_size=5))
    def test_delete_works_on_existing(self, values):
        """del should work on existing keys."""
        cache = make_tlru(maxsize=5, timer=FakeTimer(100))
        
        for v in values:
            cache[v] = v
        
        deleted = []
        for v in values:
            if v in cache:
                del cache[v]
                deleted.append(v)
        
        for v in deleted:
            assert v not in cache


class TestMaxSizeEviction:
    def test_evicts_least_recently_used(self):
        """When full, should evict based on LRU order."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(100))
        cache[1] = "a"
        cache[2] = "b"
        cache[3] = "c"  # Should evict 1 (oldest)
        
        assert 1 not in cache
        assert 2 in cache
        assert 3 in cache

    def test_eviction_respects_ttl(self):
        """Eviction should consider TTL before LRU."""
        cache = make_tlru(maxsize=3, timer=FakeTimer(10))
        cache[1] = "a"  # expires at 10
        cache[2] = "b"  # expires at 10
        cache[3] = "c"  # expires at 10
        cache.timer.tick()  # All expired
        
        # Insert new item, should trigger eviction of expired items
        cache[4] = "d"
        assert 1 not in cache
        assert 2 not in cache
        assert 3 not in cache
        assert 4 in cache


class TestCustomTTUFunction:
    def test_ttu_function_called_correctly(self):
        """ttu function should receive key, value, timer()."""
        calls = []
        def my_ttu(k, v, t):
            calls.append((k, v, t))
            return t + 10
        
        cache = make_tlru(maxsize=1, ttu=my_ttu, timer=FakeTimer(100))
        cache[1] = "a"
        
        assert len(calls) == 1
        assert calls[0][0] == 1
        assert calls[0][1] == "a"
        assert calls[0][2] == 100

    def test_ttu_result_affects_expiry(self):
        """Result of ttu determines actual expiry time."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(100))
        cache[1] = "a"  # expires at 110
        cache.timer.tick()  # Now at 101, still valid
        assert 1 in cache
        cache.timer.tick()  # Now at 102, still valid
        assert 1 in cache
        cache.timer.tick()  # Now at 103, still valid
        assert 1 in cache
        cache.timer.tick()  # Now at 104, still valid
        assert 1 in cache
        cache.timer.tick()  # Now at 105, expired
        assert 1 not in cache


class TestClearAndReset:
    def test_clear_removes_all_items(self):
        """clear() should remove all items."""
        cache = make_tlru(maxsize=5, timer=FakeTimer(100))
        for i in range(5):
            cache[i] = i
        
        cache.clear()
        assert len(cache) == 0
        for i in range(5):
            assert i not in cache

    def test_clear_then_add(self):
        """After clear, can add new items."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(100))
        cache[1] = "a"
        cache.clear()
        cache[1] = "b"
        assert cache[1] == "b"
        assert len(cache) == 1


class TestLenAndSize:
    def test_len_matches_items_count(self):
        """len(cache) should match number of non-expired items."""
        cache = make_tlru(maxsize=3, timer=FakeTimer(100))
        cache[1] = "a"
        cache[2] = "b"
        cache[3] = "c"
        
        assert len(cache) == 3
        cache.timer.tick()  # All expired
        assert len(cache) == 0

    def test_currsize_matches_len(self):
        """currsize() should match len()."""
        cache = make_tlru(maxsize=3, timer=FakeTimer(100))
        cache[1] = "a"
        cache[2] = "b"
        
        assert cache.currsize() == len(cache)
        assert cache.currsize() == 2


class TestGetSetDefaultMethods:
    def test_get_with_default_on_missing(self):
        """get(key, default) should return default for missing/expired keys."""
        cache = make_tlru(maxsize=1, timer=FakeTimer(100))
        cache[1] = "a"
        cache.timer.tick()  # Expired
        
        assert cache.get(1, "default") == "default"
        assert cache.get(2, "other") == "other"

    def test_setdefault_creates_if_missing(self):
        """setdefault should create entry if key missing."""
        cache = make_tlru(maxsize=2, timer=FakeTimer(100))
        result = cache.setdefault(1, "new")
        assert result == "new"
        assert cache[1] == "new"

    def test_pop_returns_value_or_default(self):
        """pop(key, default) should return value or default."""
        cache = make_tlru(maxsize=1, timer=FakeTimer(100))
        cache[1] = "a"
        
        assert cache.pop(1) == "a"
        assert 1 not in cache
        
        assert cache.pop(2, "default") == "default"
        assert 2 not in cache
