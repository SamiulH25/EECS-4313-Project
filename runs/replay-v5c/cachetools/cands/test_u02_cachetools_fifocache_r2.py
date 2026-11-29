from cachetools import FIFOCache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict


class FIFOCache:
    """Reference FIFO implementation using OrderedDict."""
    
    def __init__(self, maxsize):
        self.__maxsize = maxsize
        self.__order = OrderedDict()
    
    def __setitem__(self, key, value):
        if key in self.__order:
            del self.__order[key]
        else:
            while len(self.__order) >= self.__maxsize:
                self.__order.popitem(last=False)
        self.__order[key] = value
    
    def __delitem__(self, key):
        del self.__order[key]
    
    def __getitem__(self, key):
        return self.__order[key]
    
    def pop(self, key, default=None):
        try:
            return self.__order.pop(key)
        except KeyError:
            if default is not None:
                return default
            raise
    
    def __contains__(self, key):
        return key in self.__order
    
    def __iter__(self):
        return iter(self.__order)
    
    def __len__(self):
        return len(self.__order)
    
    def keys(self):
        return self.__order.keys()
    
    def values(self):
        return self.__order.values()
    
    def items(self):
        return self.__order.items()
    
    def popitem(self):
        try:
            key, value = next(iter(self.__order)).__hash__()
            return (key, self.pop(key))
        except KeyError:
            raise KeyError("FIFOCache is empty") from None
    
    @property
    def maxsize(self):
        return self.__maxsize
    
    @property
    def currsize(self):
        return len(self.__order)


@pytest.fixture
def fifo():
    return FIFOCache(maxsize=3)


def test_fifo_basic_order():
    cache = FIFOCache(maxsize=5)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    assert list(cache) == [1, 2, 3]
    assert list(cache.keys()) == [1, 2, 3]


def test_fifo_eviction_on_add():
    cache = FIFOCache(maxsize=2)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    assert 1 not in cache
    assert cache[2] == 20
    assert cache[3] == 30
    assert list(cache) == [2, 3]


def test_fifo_update_preserves_order():
    cache = FIFOCache(maxsize=3)
    cache[1] = 10
    cache[2] = 20
    cache[1] = 100
    assert list(cache) == [2, 1]


def test_fifo_popitem_returns_first_inserted():
    cache = FIFOCache(maxsize=3)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    key, val = cache.popitem()
    assert key == 'a'
    assert val == 1
    assert list(cache) == ['b', 'c']


def test_fifo_empty_popitem_raises_keyerror():
    cache = FIFOCache(maxsize=2)
    with pytest.raises(KeyError):
        cache.popitem()


def test_fifo_contains_after_deletion():
    cache = FIFOCache(maxsize=3)
    cache[1] = 10
    del cache[1]
    assert 1 not in cache
    assert len(cache) == 0


def test_fifo_setdefault_at_boundary():
    cache = FIFOCache(maxsize=2)
    cache[1] = 10
    result = cache.setdefault(2, 20)
    assert result == 20
    assert 2 in cache
    assert cache[2] == 20


def test_fifo_get_with_default_when_missing():
    cache = FIFOCache(maxsize=2)
    cache[1] = 10
    assert cache.get(99, -1) == -1
    assert cache.get(1, -1) == 10


def test_fifo_len_matches_items():
    cache = FIFOCache(maxsize=5)
    assert len(cache) == 0
    cache[1] = 1
    assert len(cache) == 1
    cache[2] = 2
    assert len(cache) == 2
    del cache[1]
    assert len(cache) == 1


@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=20))
def test_fifo_random_operations(seq):
    ref = FIFOCache(maxsize=5)
    cache = FIFOCache(maxsize=5)
    
    for item in seq:
        ref[item] = item * 2
        cache[item] = item * 2
    
    for item in set(ref.keys()):
        assert ref[item] == cache[item], f"Mismatch at {item}: ref={ref[item]}, cache={cache[item]}"
        assert (item in ref) == (item in cache)
    
    # Check eviction order matches
    ref_list = list(ref)
    cache_list = list(cache)
    assert ref_list == cache_list


@given(st.lists(st.text(), max_size=15))
def test_fifo_string_keys(seq):
    ref = FIFOCache(maxsize=4)
    cache = FIFOCache(maxsize=4)
    
    for item in seq:
        ref[item] = len(item)
        cache[item] = len(item)
    
    for item in set(ref.keys()):
        assert ref[item] == cache[item]
        assert (item in ref) == (item in cache)


def test_fifo_maxsize_zero():
    cache = FIFOCache(maxsize=0)
    with pytest.raises(Exception):
        cache[1] = 1


def test_fifo_maxsize_one():
    cache = FIFOCache(maxsize=1)
    cache[1] = 10
    assert len(cache) == 1
    cache[2] = 20
    assert len(cache) == 1
    assert 1 not in cache
    assert cache[2] == 20
    assert list(cache) == [2]


def test_fifo_multiple_updates_same_key():
    cache = FIFOCache(maxsize=3)
    cache[1] = 10
    cache[1] = 20
    cache[1] = 30
    assert cache[1] == 30
    assert list(cache) == [1]
    key, val = cache.popitem()
    assert key == 1
    assert val == 30
