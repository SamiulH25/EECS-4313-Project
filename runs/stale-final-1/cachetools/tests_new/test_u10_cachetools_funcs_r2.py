"""Tests for cachetools.cached decorator - exposing bugs in counter tracking."""
from cachetools import *
import pytest
from hypothesis import given, settings, strategies as st
import random
from cachetools import cached, LRUCache, TTLCache
from collections import OrderedDict

def prop_cached_counter_initial_zero(r):
    """Counter should start at 0, not some other value."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    assert func.cache_info().hits == 0, f'hits should be 0, got {func.cache_info().hits}'
    assert func.cache_info().misses == 0, f'misses should be 0, got {func.cache_info().misses}'

def prop_cached_none_cache_info_misses_increment_by_one(r):
    """With no cache and info=True, each call should increment misses by exactly 1."""
    cache = None

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    info = func.cache_info()
    assert info.misses == 3, f'misses should be 3 after 3 calls, got {info.misses}'
    assert info.hits == 0, f'hits should be 0, got {info.hits}'

def prop_cached_none_cache_info_hits_after_second_call(r):
    """Second call to same argument should be a hit."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'hits should be 1 after second call, got {info.hits}'
    assert info.misses == 1, f'misses should be 1, got {info.misses}'

def prop_cached_none_cache_info_clear_resets_to_zero(r):
    """cache_clear should reset both counters to 0."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 0, f'hits should be 0 after clear, got {info.hits}'
    assert info.misses == 0, f'misses should be 0 after clear, got {info.misses}'

def prop_cached_none_cache_info_misses_count_correct_after_clear(r):
    """After clear, misses should be 0, not 1."""
    cache = None

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func.cache_clear()
    info = func.cache_info()
    assert info.misses == 0, f'misses should be 0 after clear, got {info.misses}'

def prop_cached_none_cache_info_hits_count_correct_after_clear(r):
    """After clear, hits should be 0, not 1."""
    cache = None

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 0, f'hits should be 0 after clear, got {info.hits}'

def prop_cached_with_cache_info_hits_increment_on_hit(r):
    """With cache and no lock, hits should increment on cache hits."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'hits should be 1, got {info.hits}'

def prop_cached_with_lock_info_hits_increment_on_hit(r):
    """With cache and lock, hits should increment on cache hits."""
    from threading import Lock
    lock = Lock()
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True, lock=lock)
    def func(x):
        return x * 2
    func(1)
    func(1)
    info = func.cache_info()
    assert info.hits == 1, f'hits should be 1, got {info.hits}'

def prop_cached_none_cache_info_misses_not_doubled(r):
    """Misses should increment by 1, not 2 per call."""
    cache = None

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    info = func.cache_info()
    assert info.misses == 3, f'misses should be 3, got {info.misses}'

def prop_cached_with_cache_info_hits_after_first_call(r):
    """After first call, hits should be 0."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.hits == 0, f'hits should be 0 after first call, got {info.hits}'
    assert info.misses == 1, f'misses should be 1, got {info.misses}'

def prop_cached_with_cache_info_hits_after_many_hits(r):
    """After many hits, hits counter should reflect actual hits."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(10):
        func(i)
    for i in range(10):
        func(i)
    info = func.cache_info()
    assert info.hits == 10, f'hits should be 10, got {info.hits}'

def prop_cached_with_cache_info_hits_after_many_misses(r):
    """After many misses, misses counter should reflect actual misses."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    for i in range(100):
        func(i)
    info = func.cache_info()
    assert info.misses == 100, f'misses should be 100, got {info.misses}'

def prop_cached_with_cache_info_hits_misses_sum_equals_total_calls(r):
    """hits + misses should equal total number of calls."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    calls = 0
    for i in range(50):
        calls += 1
        func(i)
    info = func.cache_info()
    assert info.hits + info.misses == calls, f'hits+misses should equal {calls}, got {info.hits}+{info.misses}'

def test_cached_none_cache_info_hits_after_clear():
    """Test that hits reset to 0 after clear with no cache."""
    cache = None

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func.cache_clear()
    info = func.cache_info()
    assert info.hits == 0, f'Expected hits=0 after clear, got {info.hits}'

def test_cached_with_cache_info_hits_increment():
    """Test that hits increment correctly with cache."""
    cache = LRUCache(maxsize=128)

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    info = func.cache_info()
    assert info.misses == 3, f'Expected misses=3, got {info.misses}'
    assert info.hits == 0, f'Expected hits=0, got {info.hits}'
    func(1)
    func(2)
    info = func.cache_info()
    assert info.hits == 2, f'Expected hits=2, got {info.hits}'
    assert info.misses == 3, f'Expected misses=3, got {info.misses}'

def test_cached_none_cache_clear():
    """Test cached with None cache and clear."""

    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    func(1)
    func.cache_clear()
    info = func.cache_info()
    assert info.misses == 0, f'Expected misses=0 after clear, got {info.misses}'
    assert info.hits == 0, f'Expected hits=0 after clear, got {info.hits}'

def test_prop_cached_none_cache_info_misses_increment_by_one_seed1():
    prop_cached_none_cache_info_misses_increment_by_one(random.Random(1))

def test_prop_cached_none_cache_info_hits_after_second_call_seed0():
    prop_cached_none_cache_info_hits_after_second_call(random.Random(0))

def test_prop_cached_none_cache_info_hits_after_second_call_seed1():
    prop_cached_none_cache_info_hits_after_second_call(random.Random(1))

def test_prop_cached_none_cache_info_misses_count_correct_after_clear_seed0():
    prop_cached_none_cache_info_misses_count_correct_after_clear(random.Random(0))

def test_prop_cached_none_cache_info_misses_count_correct_after_clear_seed1():
    prop_cached_none_cache_info_misses_count_correct_after_clear(random.Random(1))

def test_prop_cached_none_cache_info_hits_count_correct_after_clear_seed0():
    prop_cached_none_cache_info_hits_count_correct_after_clear(random.Random(0))

def test_prop_cached_none_cache_info_hits_count_correct_after_clear_seed1():
    prop_cached_none_cache_info_hits_count_correct_after_clear(random.Random(1))

def test_prop_cached_with_cache_info_hits_increment_on_hit_seed0():
    prop_cached_with_cache_info_hits_increment_on_hit(random.Random(0))

def test_prop_cached_with_cache_info_hits_increment_on_hit_seed1():
    prop_cached_with_cache_info_hits_increment_on_hit(random.Random(1))

def test_prop_cached_none_cache_info_misses_not_doubled_seed1():
    prop_cached_none_cache_info_misses_not_doubled(random.Random(1))

def test_prop_cached_with_cache_info_hits_after_many_hits_seed0():
    prop_cached_with_cache_info_hits_after_many_hits(random.Random(0))

def test_prop_cached_with_cache_info_hits_after_many_hits_seed1():
    prop_cached_with_cache_info_hits_after_many_hits(random.Random(1))
