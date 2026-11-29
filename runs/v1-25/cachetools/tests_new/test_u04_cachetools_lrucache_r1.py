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

@given(st.integers(min_value=0, max_value=10), st.integers(min_value=1, max_value=10))
def test_setitem_with_getsizeof(size, maxsize):
    """Test __setitem__ with various sizes including boundary cases."""
    cache = LRUCache(maxsize=maxsize, getsizeof=lambda x: size)
    items = [(f'k{i}', i * size) for i in range(5)]
    for key, value in items:
        cache[key] = value
    for key, expected_val in items:
        assert cache[key] == expected_val, f'Expected {expected_val} for {key}, got {cache[key]}'
    assert len(cache) <= maxsize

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

def test_getitem_updates_access_order():
    """Test __getitem__ updates access order without removing."""
    cache = LRUCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']
    order = list(cache.keys())
    assert order == ['b', 'c', 'a'], f"Expected ['b', 'c', 'a'], got {order}"

def test_differential_random_ops():
    """Differential test comparing LRUCache with reference implementation."""

    @given(st.lists(st.integers(min_value=0, max_value=99), min_size=0, max_size=20))
    def test_random_ops(items):
        maxsize = 5
        ref_cache = ReferenceLRUCache(maxsize)
        for item in items:
            cache = LRUCache(maxsize)
            ref = ReferenceLRUCache(maxsize)
            for val in range(100):
                key = item + val
                cache[key] = val
                ref[key] = val
            assert len(cache) == len(ref), f'Length mismatch after insertions: {len(cache)} vs {len(ref)}'
            for key in list(cache.keys()):
                assert cache[key] == ref[key], f'Value mismatch at {key}'
        cache = LRUCache(maxsize)
        ref = ReferenceLRUCache(maxsize)
        for val in range(100):
            key = item + val
            cache[key] = val
            ref[key] = val
        for val in range(50):
            key = item + val
            _ = cache[key]
            _ = ref[key]
        assert list(cache.keys()) == list(ref.keys()), f'Order mismatch after gets: {list(cache.keys())} vs {list(ref.keys())}'
    test_random_ops()

def test_many_operations_consistency():
    """Test consistency with many random operations."""
    cache = LRUCache(maxsize=10)
    for i in range(50):
        cache[i] = i * 2
    for i in range(50):
        assert cache[i] == i * 2
    for i in range(0, 50, 10):
        _ = cache[i]
    order = list(cache.keys())
    assert 0 in order
    assert 10 in order
    assert 20 in order
    assert 40 in order
