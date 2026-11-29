from cachetools import *
import math
import pytest
from hypothesis import given, settings, strategies as st
from cachetools import TLRUCache

class FakeTimer:

    def __init__(self, start=0):
        self.current = start

    def __call__(self):
        return self.current

    def tick(self):
        self.current += 1

def default_ttu(key, value, time):
    return time + 100

class SimpleModelCache:
    """Reference model using OrderedDict for LRU behavior."""

    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = {}
        self._order = []

    def __setitem__(self, key, value):
        if key in self._data:
            self._order.remove(key)
        self._data[key] = value
        self._order.append(key)
        while len(self._data) > self.maxsize:
            oldest = self._order.pop(0)
            del self._data[oldest]

    def __getitem__(self, key):
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]

    def __contains__(self, key):
        return key in self._data

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        self._order.remove(key)

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def popitem(self):
        if not self._data:
            raise KeyError('popitem from empty cache')
        key = next(iter(self._data))
        return (key, self._data.pop(key))

class TestDelItemBoundary:

    @pytest.mark.parametrize('maxsize', [1, 3])
    def test_delitem_raises_on_expired(self, maxsize):
        timer = FakeTimer(0)
        cache = TLRUCache(maxsize=maxsize, ttu=lambda k, v, t: t + 5, timer=timer)
        cache['a'] = 'x'
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        with pytest.raises(KeyError):
            del cache['a']

class TestExpireMethodBoundary:

    @pytest.mark.parametrize('maxsize', [1, 3])
    def test_expire_with_none_time_uses_current_timer(self, maxsize):
        timer = FakeTimer(0)
        cache = TLRUCache(maxsize=maxsize, ttu=lambda k, v, t: t + 5, timer=timer)
        cache['a'] = 'x'
        cache['b'] = 'y'
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        timer.tick()
        result = cache.expire()
        assert len(result) == 2

    @pytest.mark.parametrize('maxsize', [1, 3])
    def test_expire_does_not_remove_non_expired(self, maxsize):
        timer = FakeTimer(0)
        cache = TLRUCache(maxsize=maxsize, ttu=lambda k, v, t: t + 100, timer=timer)
        cache['a'] = 'x'
        cache['b'] = 'y'
        result = cache.expire()
        assert len(result) == 0
        assert 'a' in cache
        assert 'b' in cache
