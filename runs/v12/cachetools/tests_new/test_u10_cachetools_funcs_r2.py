"""Tests for cachetools.cached decorator focusing on edge cases and parameter handling."""
from cachetools import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
import collections
from cachetools import cached, LRUCache, keys

def reference_cached(cache, key_func=keys.hashkey, lock=None, info=False):
    """Reference implementation that correctly implements cached behavior."""
    hits = misses = 0

    def wrapper(*args, **kwargs):
        nonlocal hits, misses
        k = key_func(*args, **kwargs)
        try:
            if lock is not None:
                with lock:
                    result = cache[k]
                    hits += 1
                    return result
            else:
                result = cache[k]
                hits += 1
                return result
        except KeyError:
            if lock is not None:
                with lock:
                    misses += 1
            else:
                misses += 1
            v = func(*args, **kwargs)
            try:
                if lock is not None:
                    with lock:
                        return cache.setdefault(k, v)
                else:
                    return cache.setdefault(k, v)
            except ValueError:
                return v

    def cache_clear():
        nonlocal hits, misses
        if lock is not None:
            with lock:
                cache.clear()
        else:
            cache.clear()
        hits = misses = 0

    def cache_info():
        if lock is not None:
            with lock:
                return _CacheInfo(hits, misses, None, len(cache))
        else:
            return _CacheInfo(hits, misses, None, len(cache))
    wrapper.cache = cache
    wrapper.cache_key = key_func
    wrapper.cache_lock = lock
    wrapper.cache_clear = cache_clear
    wrapper.cache_info = cache_info
    return wrapper

class _CacheInfo:
    """Simple cache info class for testing."""

    def __init__(self, hits, misses, maxsize, currsize):
        self.hits = hits
        self.misses = misses
        self.maxsize = maxsize
        self.currsize = currsize

def get_cache_info(obj):
    """Extract cache info from a cached function."""
    info = obj.cache_info()
    return (info.hits, info.misses, info.maxsize, info.currsize)

def test_cache_none_info_true_misses_increment_by_one():
    """Test that with cache=None and info=True, misses increment by exactly 1 per call."""

    @cached(cache=None, key=lambda *a, **k: 'x', info=True)
    def func():
        return 42
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == 2, f'Expected misses=2, got {misses}'

def test_cache_none_info_true_hits_not_incremented():
    """Test that with cache=None and info=True, hits are never incremented (no cache)."""

    @cached(cache=None, key=lambda *a, **k: 'x', info=True)
    def func():
        return 42
    for _ in range(10):
        func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == 10, f'Expected misses=10, got {misses}'

def test_cache_none_info_true_counter_reset_on_clear():
    """Test that with cache=None and info=True, counters reset to 0 after clear."""

    @cached(cache=None, key=lambda *a, **k: 'x', info=True)
    def func():
        return 42
    func()
    func()
    hits_before, misses_before, _, _ = get_cache_info(func)
    assert misses_before == 2, f'Expected misses=2, got {misses_before}'
    func.cache_clear()
    hits_after, misses_after, _, _ = get_cache_info(func)
    assert hits_after == 0, f'Expected hits=0 after clear, got {hits_after}'
    assert misses_after == 0, f'Expected misses=0 after clear, got {misses_after}'

def test_cache_mapping_hit_counter_increases():
    """Test that with a cache mapping, hits are incremented on cache hits."""
    cache = {}

    @cached(cache=cache, key=lambda *a, **k: 'key1', info=True)
    def func():
        return 42
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 1, f'Expected hits=1, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'

def test_cache_with_different_keys():
    """Test that different keys result in different cache entries."""
    cache = {}

    @cached(cache=cache, key=lambda *a, **k: ('a', a[0]), info=True)
    def func(x):
        return x * 2

    @cached(cache=cache, key=lambda *a, **k: ('b', a[0]), info=True)
    def func2(x):
        return x * 3
    func(10)
    func2(10)
    hits1, misses1, _, _ = get_cache_info(func)
    hits2, misses2, _, _ = get_cache_info(func2)
    assert misses1 == 1, f'Expected misses1=1, got {misses1}'
    assert misses2 == 1, f'Expected misses2=1, got {misses2}'
    func(10)
    func2(10)
    hits1, misses1, _, _ = get_cache_info(func)
    hits2, misses2, _, _ = get_cache_info(func2)
    assert hits1 == 1, f'Expected hits1=1, got {hits1}'
    assert hits2 == 1, f'Expected hits2=1, got {hits2}'

@given(st.integers(min_value=0, max_value=100), st.booleans())
@settings(max_examples=50)
def prop_counter_reset_zero(seed, use_lock):
    """Property test: counters should reset to 0 after clear."""
    import random
    random.seed(seed)
    cache = LRUCache(maxsize=10) if not use_lock else {}
    lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})() if use_lock else None

    @cached(cache=cache, key=lambda *a, **k: 'x', lock=lock, info=True)
    def func():
        return 42
    for _ in range(random.randint(1, 5)):
        func()
    hits_before, misses_before, _, _ = get_cache_info(func)
    func.cache_clear()
    hits_after, misses_after, _, _ = get_cache_info(func)
    assert hits_after == 0, f'Expected hits=0 after clear, got {hits_after}'
    assert misses_after == 0, f'Expected misses=0 after clear, got {misses_after}'

@given(st.integers(min_value=0, max_value=100), st.integers(min_value=0, max_value=10))
@settings(max_examples=50)
def prop_cache_none_misses_increment_by_one(seed, num_calls):
    """Property test: with cache=None, misses should increment by exactly 1 per call."""
    import random
    random.seed(seed)

    @cached(cache=None, key=lambda *a, **k: 'x', info=True)
    def func():
        return 42
    for _ in range(num_calls):
        func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == num_calls, f'Expected misses={num_calls}, got {misses}'

@given(st.integers(min_value=0, max_value=100))
@settings(max_examples=50)
def prop_lru_cache_hit_counter_increases(seed):
    """Property test: with LRU cache, hits should increment on repeated calls."""
    import random
    random.seed(seed)
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, key=lambda *a, **k: 'x', info=True)
    def func():
        return 42
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 1, f'Expected hits=1, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'

@given(st.integers(min_value=0, max_value=100))
@settings(max_examples=50)
def prop_lru_cache_with_lock_hit_counter(seed):
    """Property test: with LRU cache and lock, hits should increment on repeated calls."""
    import random
    random.seed(seed)
    lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, key=lambda *a, **k: 'x', lock=lock, info=True)
    def func():
        return 42
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 0, f'Expected hits=0, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'
    func()
    hits, misses, _, _ = get_cache_info(func)
    assert hits == 1, f'Expected hits=1, got {hits}'
    assert misses == 1, f'Expected misses=1, got {misses}'
