from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
from cachetools import LRUCache

class ReferenceLRUCache:
    """Reference implementation of LRU cache for testing."""

    def __init__(self, maxsize):
        self._maxsize = maxsize
        self._data = {}
        self._order = OrderedDict()

    def __getitem__(self, key):
        value = self._data[key]
        self._order.move_to_end(key)
        return value

    def __setitem__(self, key, value):
        if key in self._data:
            del self._order[key]
        else:
            while len(self._data) >= self._maxsize:
                oldest_key, _ = self._order.popitem(last=False)
                del self._data[oldest_key]
        self._data[key] = value
        self._order[key] = None

    def __delitem__(self, key):
        del self._data[key]
        del self._order[key]

    def popitem(self):
        try:
            key, _ = self._order.popitem(last=False)
            return (key, self._data.pop(key))
        except KeyError:
            raise KeyError('%s is empty' % type(self).__name__) from None

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def getsizeof(self, value):
        return 1

def compare_caches(lru_cache_obj, ref_cache):
    """Compare the state and behavior of LRU cache with reference."""
    assert set(lru_cache_obj.keys()) == set(ref_cache.keys()), f'Keys differ: {lru_cache_obj.keys()} vs {ref_cache.keys()}'
    for key in lru_cache_obj:
        assert lru_cache_obj[key] == ref_cache[key], f'Value mismatch at key {key}: {lru_cache_obj[key]} vs {ref_cache[key]}'
    lru_order = list(lru_cache_obj.keys())
    ref_order = list(ref_cache.keys())
    assert lru_order == ref_order, f'Order differs: {lru_order} vs {ref_order}'

def test_setitem_update_existing():
    """Test __setitem__ updates existing item and moves it to end."""
    cache = LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['a'] = 10
    assert cache['a'] == 10
    assert cache['b'] == 2
    order = list(cache.keys())
    assert order == ['b', 'a'], f"Expected ['b', 'a'], got {order}"
