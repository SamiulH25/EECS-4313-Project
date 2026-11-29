"""Tests for TLRUCache boundary conditions and risk points."""
from cachetools import TLRUCache
from cachetools import *
import collections
import heapq
import pytest
from hypothesis import given, strategies as st
import random

def mock_timer(start=0, step=1):
    """Mock timer that can be advanced."""
    time = [start]

    def timer():
        return time[0]

    def __enter__():
        return time

    def __exit__(*args):
        pass
    timer.__enter__ = __enter__
    timer.__exit__ = __exit__
    return timer

def make_ttu_fixed(now, expires):
    """TTU function that returns fixed expiration."""

    def ttu(key, value, _now):
        return expires
    return ttu

def make_ttu_relative(now, ttl):
    """TTU function that returns now + ttl."""

    def ttu(key, value, _now):
        return _now + ttl
    return ttu

class ReferenceTLRUCache:
    """Reference implementation for differential testing."""

    def __init__(self, maxsize, ttu, timer=mock_timer):
        self.__maxsize = maxsize
        self.__ttu = ttu
        self.__timer = timer()
        self.__items = collections.OrderedDict()
        self.__order = []
        self.__heap = []
        self.__heapify()

    def __timer(self):
        return self.__timer

    def __heapify(self):
        heapq.heapify(self.__heap)

    def __ttu(self, key, value, now):
        return self.__ttu(key, value, now)

    def __getitem(self, key):
        value = self.__items[key]
        self.__items.move_to_end(key)
        return value

    def __setitem__(self, key, value):
        with self.__timer as time:
            expires = self.__ttu(key, value, time)
            if not time <= expires:
                return
            self.__expire(time)
            self.__items[key] = value
        try:
            self.__getitem(key).removed = True
        except KeyError:
            pass
        item = collections.namedtuple('Item', ['key', 'expires', 'removed'])
        self.__items[key] = item(key, expires, False)
        heapq.heappush(self.__heap, item)

    def __getitem__(self, key):
        try:
            item = self.__items[key]
        except KeyError:
            raise KeyError(key)
        if self.__timer() > item.expires:
            raise KeyError(key)
        return self.__items[key].__dict__['value']

    def __contains__(self, key):
        try:
            item = self.__items[key]
        except KeyError:
            return False
        return self.__timer() <= item.expires

    def __delitem__(self, key):
        with self.__timer as time:
            self.__items.pop(key)
        item = self.__items.get(key)
        if item is None or self.__timer() > item.expires:
            raise KeyError(key)

    def __iter__(self):
        for curr in self.__heap:
            if self.__timer() <= curr.expires and (not curr.removed):
                yield curr.key

    def __len__(self):
        return len(self.__items)

    def __expire(self, time):
        while self.__heap and (self.__heap[0].removed or time > self.__heap[0].expires):
            item = heapq.heappop(self.__heap)
            if not item.removed:
                del self.__items[item.key]

    def expire(self, time=None):
        if time is None:
            time = self.__timer()
        self.__expire(time)

    def popitem(self):
        self.__expire(self.__timer())
        try:
            key = next(iter(self.__items))
        except StopIteration:
            raise KeyError(f'{self.__class__.__name__} is empty') from None
        return (key, self.pop(key))

    def pop(self, key, default=None):
        try:
            value = self.__items.pop(key)
            return value
        except KeyError:
            if default is not None:
                return default
            raise

    def clear(self):
        self.__items.clear()
        self.__heap.clear()
        self.__heapify()

class TestBoundaryConditions:
    """Tests targeting boundary conditions at risk points."""

    def test_expire_removes_at_exact_time(self):
        """expire() should remove items exactly at expiry time."""
        timer = mock_timer(start=100)
        cache = TLRUCache(maxsize=10, ttu=make_ttu_fixed(100, 100), timer=timer)
        cache['key'] = 'value'
        timer.__enter__().append(100)
        expired = list(cache.expire())
        assert len(expired) == 1
        assert expired[0][0] == 'key'

class TestBoundaryValues:
    """Tests for specific boundary values at risk points."""

    def test_getitem_after_expiry(self):
        """Items after expiry should raise KeyError."""
        timer = mock_timer(start=100)
        cache = TLRUCache(maxsize=10, ttu=make_ttu_fixed(100, 100), timer=timer)
        cache['key'] = 'value'
        timer.__enter__().append(101)
        with pytest.raises(KeyError):
            cache['key']

    def test_delitem_after_expiry(self):
        """Items after expiry should raise KeyError on delete."""
        timer = mock_timer(start=100)
        cache = TLRUCache(maxsize=10, ttu=make_ttu_fixed(100, 100), timer=timer)
        cache['key'] = 'value'
        timer.__enter__().append(101)
        with pytest.raises(KeyError):
            del cache['key']

    def test_expire_after_expiry(self):
        """expire() should remove items after expiry."""
        timer = mock_timer(start=100)
        cache = TLRUCache(maxsize=10, ttu=make_ttu_fixed(100, 100), timer=timer)
        cache['key'] = 'value'
        timer.__enter__().append(101)
        expired = list(cache.expire())
        assert len(expired) == 1
        assert 'key' not in cache
