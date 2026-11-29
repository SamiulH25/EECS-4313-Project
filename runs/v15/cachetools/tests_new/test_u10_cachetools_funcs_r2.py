"""Tests for cachetools.cached decorator - exposing bugs in hit/miss counting."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import cached, LRUCache

@pytest.mark.parametrize('info', [True, False])
def test_hit_counter_increments_on_cache_hit(info):
    """Cache hits should increment the hits counter."""
    cache = {}

    @cached(cache=cache, info=info)
    def func(x):
        return x * 2
    func(1)
    if info:
        assert func.cache_info().hits == 0
    else:
        assert func.cache_info is None
    func(1)
    if info:
        assert func.cache_info().hits == 1, 'Hit counter should be 1 after second call'
    else:
        assert cache[1] == 2

def test_multiple_hits_count_correctly():
    """Multiple cache hits should increment counter correctly."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1
    assert info.hits == 0
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 2, f'Expected 2 hits, got {info.hits}'
    assert info.misses == 1

def test_cache_info_with_lru():
    """cache_info should work with LRUCache."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(1)
    info = func.cache_info()
    assert info.hits == 1
    assert info.misses == 2
    assert info.currsize == 2

def test_multiple_keys_same_value():
    """Different keys with same result should have independent hit counts."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return 42
    func(1)
    func(2)
    info = func.cache_info()
    assert info.misses == 2
    assert info.hits == 0
    func(1)
    func(2)
    info = func.cache_info()
    assert info.hits == 2
    assert info.misses == 2

def test_cache_clear_without_lock_resets_counters():
    """cache_clear without lock should reset counters to 0."""
    cache = {}

    @cached(cache=cache, lock=None, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(1)
    info_before = func.cache_info()
    assert info_before.hits == 1
    assert info_before.misses == 2
    func.cache_clear()
    info_after = func.cache_info()
    assert info_after.hits == 0
    assert info_after.misses == 0

def test_cache_info_accumulates_correctly():
    """cache_info should accumulate hits and misses correctly over many operations."""
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(1)
    func(3)
    func(1)
    func(1)
    info = func.cache_info()
    assert info.misses == 3
    assert info.hits == 3
