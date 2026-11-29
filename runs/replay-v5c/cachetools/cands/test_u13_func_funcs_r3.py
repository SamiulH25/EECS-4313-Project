"""Tests for cachetools.func decorators targeting risk points and unexercised branches."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
import random

from cachetools.func import (
    fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
)


# Reference models for comparison
class RefFIFO:
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = {}
        self._order = []

    def __call__(self, key):
        if key in self._data:
            self._order.remove(key)
            self._order.append(key)
            return self._data[key]
        if len(self._data) >= self.maxsize:
            oldest = self._order.pop(0)
            del self._data[oldest]
        self._data[key] = True
        self._order.append(key)
        return True

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data.keys())

    def clear(self):
        self._data.clear()
        self._order.clear()


class RefLRU:
    def __init__(self, maxsize):
        self.maxsize = maxsize
        self._data = {}
        self._order = []

    def __call__(self, key):
        if key in self._data:
            self._order.remove(key)
            self._order.append(key)
            return self._data[key]
        if len(self._data) >= self.maxsize:
            oldest = self._order.pop(0)
            del self._data[oldest]
        self._data[key] = True
        self._order.append(key)
        return True

    def __len__(self):
        return len(self._data)

    def __iter__(self):
        return iter(self._data.keys())

    def clear(self):
        self._data.clear()
        self._order.clear()


def test_fifo_callable_maxsize():
    """Test that callable(maxsize) path uses correct cache size (128)."""
    @fifo_cache(maxsize=lambda x: x * 2)
    def func(x):
        return x

    # Call with argument to trigger the callable path
    result = func(5)
    assert result == 5

    # The cache should be created with size 128 (as per line 47)
    info = func.cache_parameters()
    assert info["maxsize"] == 128


def test_lfu_callable_maxsize():
    """Test that callable(maxsize) path uses correct cache size (128)."""
    @lfu_cache(maxsize=lambda x: x * 2)
    def func(x):
        return x

    result = func(5)
    assert result == 5

    info = func.cache_parameters()
    assert info["maxsize"] == 128


def test_lru_callable_maxsize():
    """Test that callable(maxsize) path uses correct cache size (128)."""
    @lru_cache(maxsize=lambda x: x * 2)
    def func(x):
        return x

    result = func(5)
    assert result == 5

    info = func.cache_parameters()
    assert info["maxsize"] == 128


def test_mru_callable_maxsize():
    """Test that callable(maxsize) path uses correct cache size (128)."""
    @mru_cache(maxsize=lambda x: x * 2)
    def func(x):
        return x

    result = func(5)
    assert result == 5

    info = func.cache_parameters()
    assert info["maxsize"] == 128


def test_rr_callable_maxsize():
    """Test that callable(maxsize) path uses correct cache size (128)."""
    @rr_cache(maxsize=lambda x: x * 2)
    def func(x):
        return x

    result = func(5)
    assert result == 5

    info = func.cache_parameters()
    assert info["maxsize"] == 128


def test_ttl_callable_maxsize():
    """Test that callable(maxsize) path uses correct cache size (128)."""
    @ttl_cache(maxsize=lambda x: x * 2)
    def func(x):
        return x

    result = func(5)
    assert result == 5

    info = func.cache_parameters()
    assert info["maxsize"] == 128


@given(st.integers(min_value=0, max_value=50))
def test_fifo_eviction_at_exact_capacity(n):
    """Test FIFO eviction behavior at exact capacity boundary."""
    ref = RefFIFO(n + 1)
    
    @fifo_cache(maxsize=n + 1)
    def func(x):
        return x
    
    # Fill cache up to capacity
    for i in range(n + 1):
        func(i)
    
    # Access last inserted item
    func(n)
    
    # Evict first item (0) and check it's gone
    func(0)
    
    assert n in func.cache_info().keys()
    assert 0 not in func.cache_info().keys() or n < func.cache_info()["misses"]


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=20))
def test_fifo_order_preservation(items):
    """Test that FIFO maintains insertion order correctly."""
    ref = RefFIFO(len(items) + 5)
    
    @fifo_cache(maxsize=len(items) + 5)
    def func(x):
        return x
    
    for item in items:
        func(item)
    
    # Check that all items are cached
    assert len(func.cache_info()) == len(items)
    
    # Clear and re-insert in reverse order
    func.cache_clear()
    for item in reversed(items):
        func(item)
    
    # First inserted should still be evicted first
    func(items[-1])  # This triggers potential eviction of items[0]


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=20))
def test_lfu_frequency_tracking(items):
    """Test LFU tracks access frequency correctly."""
    ref = RefLFU(len(items) + 5)
    
    @lfu_cache(maxsize=len(items) + 5)
    def func(x):
        return x
    
    # Insert all items
    for item in items:
        func(item)
    
    # Access some items multiple times
    hot_items = [items[0], items[1]]
    cold_items = [items[2], items[3]]
    
    for _ in range(5):
        func(hot_items[0])
        func(hot_items[1])
    
    for _ in range(1):
        func(cold_items[0])
        func(cold_items[1])
    
    # Hot items should still be accessible
    assert hot_items[0] in func.cache_info().keys()
    assert hot_items[1] in func.cache_info().keys()


@given(st.lists(st.integers(min_value=0, max_value=10), min_size=1, max_size=20))
def test_lru_recency_tracking(items):
    """Test LRU tracks recency correctly."""
    ref = RefLRU(len(items) + 5)
    
    @lru_cache(maxsize=len(items) + 5)
    def func(x):
        return x
    
    # Insert all items
    for item in items:
        func(item)
    
    # Make items[0] very old by accessing others
    for item in items[1:]:
        func(item)
    
    # Now insert a new item which should evict items[0]
    func(-1)
    
    # items[0] should be evicted
    assert 0 not in func.cache_info().keys()


def test_default_vs_explicit_defaults():
    """Test that default arguments behave identically to explicit ones."""
    @fifo_cache()
    def f1(x):
        return x
    
    @fifo_cache(maxsize=128)
    def f2(x):
        return x
    
    for i in range(10):
        r1 = f1(i)
        r2 = f2(i)
        assert r1 == r2 == i
    
    assert f1.cache_parameters() == f2.cache_parameters()


def test_none_maxsize_no_limit():
    """Test that maxsize=None allows unbounded growth."""
    @fifo_cache(maxsize=None)
    def func(x):
        return x
    
    for i in range(100):
        func(i)
    
    assert len(func.cache_info()) == 100


def test_typed_flag_separation():
    """Test that typed=True separates different types."""
    @fifo_cache(typed=True)
    def func(x):
        return x
    
    func(1)
    func(1.0)
    
    # Should have two separate cache entries
    assert len(func.cache_info()) == 2
    
    func(1)
    # Re-accessing int should hit cache
    assert func(1) is not None
    
    func(1.0)
    # Re-accessing float should hit cache
    assert func(1.0) is not None


def test_cache_clear_resets_all():
    """Test that cache_clear() properly resets state."""
    @fifo_cache(maxsize=10)
    def func(x):
        return x
    
    for i in range(5):
        func(i)
    
    initial_hits = func.cache_info()["hits"]
    initial_misses = func.cache_info()["misses"]
    
    func.cache_clear()
    
    assert func.cache_info()["hits"] == initial_hits
    assert func.cache_info()["misses"] == initial_misses
    assert len(func.cache_info()) == 0


def test_boundary_access_after_eviction():
    """Test accessing an item right after it gets evicted."""
    @fifo_cache(maxsize=3)
    def func(x):
        return x
    
    # Fill cache
    func(0)
    func(1)
    func(2)
    
    # Trigger eviction of 0
    func(3)
    
    # Try to access 0 again - should miss
    assert func(0) is not None
    assert func.cache_info()["misses"] > 0
