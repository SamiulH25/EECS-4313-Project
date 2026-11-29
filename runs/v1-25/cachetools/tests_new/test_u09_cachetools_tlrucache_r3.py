import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start=0):
        self.start = start
        self.time = start

    def __call__(self):
        return self.time

    def tick(self):
        self.time += 1

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

def default_ttu(_key, _value, _time):
    return _time + 1000

class TestTLRUCacheRiskPoints:

    @pytest.mark.parametrize('exact_time', [True, False])
    def test_setitem_at_exact_expiration_boundary(self, exact_time):
        """Test that setitem correctly handles the exact expiration boundary."""
        timer = FakeTimer(100)
        ttu_func = lambda k, v, t: t + (0 if exact_time else 1)
        cache = TLRUCache(maxsize=5, ttu=ttu_func, timer=timer)
        cache[1] = 'val'
        assert 1 in cache
        timer.tick()
        assert 1 not in cache

    @pytest.mark.parametrize('boundary_check', ['exact', 'before', 'after'])
    def test_expire_with_exact_time_boundaries(self, boundary_check):
        """Test expire method handles exact time boundaries correctly."""
        timer = FakeTimer(100)
        cache = TLRUCache(maxsize=5, ttu=default_ttu, timer=timer)
        cache[1] = 'val1'
        cache[2] = 'val2'
        if boundary_check == 'exact':
            timer.time = 1010
            expired = list(cache.expire())
            assert len(expired) == 0
        elif boundary_check == 'before':
            timer.time = 1009
            expired = list(cache.expire())
            assert len(expired) == 0
        else:
            timer.time = 1011
            expired = list(cache.expire())
            assert len(expired) == 2
            assert (1, 'val1') in expired
            assert (2, 'val2') in expired

    def test_expire_cleanup_threshold(self):
        """Test that expire cleans up order heap when too many items are removed."""
        timer = FakeTimer(100)
        cache = TLRUCache(maxsize=10, ttu=default_ttu, timer=timer)
        for i in range(15):
            cache[i] = f'v{i}'
        removed_count = 0
        for key in list(cache._TLRUCache__items.keys())[:7]:
            item = cache._TLRUCache__items[key]
            item.removed = True
            removed_count += 1
        timer.time = 1010
        expired = list(cache.expire())
        assert len(expired) == 15

    def test_expire_returns_correct_items_with_custom_time(self):
        """Test expire works correctly with custom time parameter."""
        timer = FakeTimer(100)
        cache = TLRUCache(maxsize=5, ttu=default_ttu, timer=timer)
        cache[1] = 'v1'
        cache[2] = 'v2'
        expired = list(cache.expire(time=1005))
        assert len(expired) == 0
        expired = list(cache.expire(time=1010))
        assert len(expired) == 0
        expired = list(cache.expire(time=1011))
        assert len(expired) == 2
        assert {1, 2} == {e[0] for e in expired}
