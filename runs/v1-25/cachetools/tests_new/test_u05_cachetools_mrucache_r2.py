import pytest
from hypothesis import given, strategies as st
import collections
from cachetools import MRUCache

class ReferenceMRUCache:
    """Reference implementation of MROC using OrderedDict with explicit order tracking."""

    def __init__(self, maxsize):
        self._maxsize = maxsize
        self._data = {}
        self._order = []

    @property
    def maxsize(self):
        return self._maxsize

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        self._order.remove(key)
        self._order.append(key)
        return self._data[key]

    def __setitem__(self, key, value):
        if key in self._data:
            self._order.remove(key)
            self._order.append(key)
            self._data[key] = value
        else:
            self._data[key] = value
            self._order.append(key)
            while len(self._data) > self._maxsize:
                oldest_key = self._order.pop(0)
                del self._data[oldest_key]

    def __delitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        self._order.remove(key)

    def popitem(self):
        """Remove and return the most recently used item."""
        if not self._data:
            raise KeyError('MRUCache is empty')
        key = self._order[-1]
        value = self._data.pop(key)
        self._order.pop()
        return (key, value)

    def get(self, key, default=None):
        return self._data.get(key, default)

    def pop(self, key, default=None):
        return self._data.pop(key, default)

    def setdefault(self, key, default=None):
        if key not in self._data:
            self._data[key] = default
            self._order.append(key)
        return self._data[key]

    def clear(self):
        self._data.clear()
        self._order.clear()

    def update(self, iterable=None, **kwargs):
        for key in iterable or ():
            self[key] = kwargs.get(key, None) if key in kwargs else None

def make_reference(maxsize):
    return ReferenceMRUCache(maxsize)

def test_delitem_removes_from_order():
    """Test that deleting an item removes it from the order."""
    cache = MRUCache(maxsize=10)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    del cache['b']
    result = cache.popitem()
    assert result == ('c', 3)
    result = cache.popitem()
    assert result == ('a', 1)
