import random
'Tests for cachetools.cached decorator with focus on counter tracking and edge cases.'
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools import cached, LRUCache, _CacheInfo

def prop_counter_tracking(r):
    """Counter tracking should be consistent across repeated calls with same key."""
    cache = {}
    key = lambda *args, **kwargs: args[0]

    @cached(cache=cache, key=key, info=True)
    def f(x):
        return x * 2
    result1 = f(1)
    info1 = f.cache_info()
    assert info1.hits == 0, f'Expected 0 hits after first call, got {info1.hits}'
    assert info1.misses == 1, f'Expected 1 miss after first call, got {info1.misses}'
    result2 = f(1)
    info2 = f.cache_info()
    assert info2.hits == 1, f'Expected 1 hit after second call, got {info2.hits}'
    assert info2.misses == 1, f'Expected 1 miss after second call, got {info2.misses}'
    result3 = f(2)
    info3 = f.cache_info()
    assert info3.hits == 1, f'Expected 1 hit after third call, got {info3.hits}'
    assert info3.misses == 2, f'Expected 2 misses after third call, got {info3.misses}'

def prop_cache_clear_resets_counters(r):
    """cache_clear() should reset hits and misses counters to zero."""
    cache = {}

    @cached(cache=cache, info=True)
    def f(x):
        return x
    f(1)
    f(1)
    f(2)
    info_before = f.cache_info()
    f.cache_clear()
    info_after = f.cache_info()
    assert info_after.hits == 0, f'Expected 0 hits after clear, got {info_after.hits}'
    assert info_after.misses == 0, f'Expected 0 misses after clear, got {info_after.misses}'

def prop_no_cache_info_true_behavior(r):
    """When cache=None and info=True, misses should be tracked correctly."""

    @cached(cache=None, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x * 2
    for _ in range(5):
        f(1)
    info = f.cache_info()
    assert info.misses == 5, f'Expected 5 misses with no cache, got {info.misses}'

def prop_cache_clear_no_cache_info_true(r):
    """cache_clear() with no cache should reset counters properly."""

    @cached(cache=None, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    for _ in range(3):
        f(1)
    info_before = f.cache_info()
    assert info_before.misses == 3, f'Expected 3 misses before clear, got {info_before.misses}'
    f.cache_clear()
    info_after = f.cache_info()
    assert info_after.misses == 0, f'Expected 0 misses after clear, got {info_after.misses}'

def prop_no_info_no_counters(r):
    """When info=False, no cache_info should be available."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=False)
    def f(x):
        return x * 2
    assert f.cache_info is None, f'Expected cache_info to be None, got {f.cache_info}'
    f.cache_clear()
    assert f.cache_info is None

def prop_lru_cache_with_info(r):
    """LRUCache with info=True should track hits and misses correctly."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x * 2
    f(1)
    info = f.cache_info()
    assert info.hits == 0
    assert info.misses == 1
    f(1)
    info = f.cache_info()
    assert info.hits == 1
    assert info.misses == 1
    f(2)
    info = f.cache_info()
    assert info.hits == 1
    assert info.misses == 2

def prop_lock_with_info(r):
    """Lock should not affect counter tracking."""
    import threading
    cache = {}
    lock = threading.Lock()

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True, lock=lock)
    def f(x):
        return x * 2
    f(1)
    f(1)
    f(2)
    info = f.cache_info()
    assert info.hits == 1, f'Expected 1 hit, got {info.hits}'
    assert info.misses == 2, f'Expected 2 misses, got {info.misses}'

def prop_cache_info_maxsize_and_currsize(r):
    """Cache info should report correct maxsize and currsize."""
    cache = LRUCache(maxsize=5)

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    info = f.cache_info()
    assert info.maxsize == 5
    f(1)
    f(2)
    f(3)
    info = f.cache_info()
    assert info.currsize == 3, f'Expected currsize 3, got {info.currsize}'

def prop_cache_info_with_plain_dict(r):
    """Plain dict cache should report maxsize as None."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    info = f.cache_info()
    assert info.maxsize is None, f'Expected maxsize None for plain dict, got {info.maxsize}'

def prop_cache_info_with_empty_cache(r):
    """Cache info should work correctly with empty cache."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    info = f.cache_info()
    assert info.hits == 0
    assert info.misses == 0
    assert info.currsize == 0

def prop_wrapper_attributes_preserved(r):
    """Wrapper should preserve cache, cache_key, cache_lock, cache_clear, cache_info attributes."""
    cache = {}
    key = lambda *args, **kwargs: args[0]
    lock = None

    @cached(cache=cache, key=key, lock=lock, info=True)
    def f(x):
        return x
    assert hasattr(f, 'cache')
    assert hasattr(f, 'cache_key')
    assert hasattr(f, 'cache_lock')
    assert hasattr(f, 'cache_clear')
    assert hasattr(f, 'cache_info')
    assert f.cache is cache
    assert f.cache_key is key
    assert f.cache_lock is lock

def prop_cache_clear_with_lock(r):
    """cache_clear() with lock should work correctly."""
    import threading
    cache = {}
    lock = threading.Lock()

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True, lock=lock)
    def f(x):
        return x
    f(1)
    f(2)
    info_before = f.cache_info()
    assert len(cache) == 2
    f.cache_clear()
    info_after = f.cache_info()
    assert len(cache) == 0
    assert info_after.currsize == 0

def prop_cache_clear_with_lock_no_info(r):
    """cache_clear() with lock but no info should work."""
    import threading
    cache = {}
    lock = threading.Lock()

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=False, lock=lock)
    def f(x):
        return x
    f(1)
    f(2)
    assert len(cache) == 2
    f.cache_clear()
    assert len(cache) == 0

def prop_cache_clear_with_lock_and_none_cache(r):
    """cache_clear() with lock and no cache should work."""
    import threading

    @cached(cache=None, key=lambda *args, **kwargs: args[0], info=False, lock=threading.Lock())
    def f(x):
        return x
    f.cache_clear()

def prop_decorator_equivalence(r):
    """Decorator with and without explicit defaults should behave identically."""
    cache = {}
    key = lambda *args, **kwargs: args[0]
    lock = None

    @cached(cache=cache, key=key, lock=lock, info=False)
    def f1(x):
        return x

    @cached(cache=cache, key=key, lock=lock, info=False)
    def f2(x):
        return x
    f1(1)
    f2(1)
    assert f1.cache is f2.cache
    assert f1.cache_key is f2.cache_key
    assert f1.cache_lock is f2.cache_lock
    assert f1.cache_info is f2.cache_info

def prop_decorator_default_info_false(r):
    """Default info=False should not create cache_info."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0])
    def f(x):
        return x
    assert f.cache_info is None, f'Expected None, got {f.cache_info}'

def prop_decorator_default_lock_none(r):
    """Default lock=None should not create lock."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0])
    def f(x):
        return x
    assert f.cache_lock is None, f'Expected None, got {f.cache_lock}'

def prop_cache_info_none_cache_info_true(r):
    """With cache=None and info=True, cache_info should return proper info."""

    @cached(cache=None, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    assert f.cache_info is not None
    for _ in range(5):
        f(1)
    info = f.cache_info()
    assert info.misses == 5
    assert info.hits == 0

def prop_cache_info_none_cache_clear_info_true(r):
    """cache_clear with cache=None and info=True should reset counters."""

    @cached(cache=None, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    for _ in range(3):
        f(1)
    info_before = f.cache_info()
    assert info_before.misses == 3
    f.cache_clear()
    info_after = f.cache_info()
    assert info_after.misses == 0
    assert info_after.hits == 0

def prop_hit_count_after_multiple_hits(r):
    """Hit count should increase with each cache hit."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    for _ in range(10):
        f(1)
    info = f.cache_info()
    assert info.hits == 10, f'Expected 10 hits, got {info.hits}'
    assert info.misses == 1, f'Expected 1 miss, got {info.misses}'

def prop_miss_count_after_multiple_misses(r):
    """Miss count should increase with each cache miss."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    for i in range(10):
        f(i)
    info = f.cache_info()
    assert info.misses == 10, f'Expected 10 misses, got {info.misses}'
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'
    assert info.currsize == 10, f'Expected currsize 10, got {info.currsize}'

def prop_cache_info_after_clear_and_reuse(r):
    """After clear, cache should work normally again."""
    cache = {}

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    f(1)
    f(2)
    f.cache_clear()
    f(1)
    f(3)
    info = f.cache_info()
    assert info.misses == 2, f'Expected 2 misses after clear, got {info.misses}'
    assert info.hits == 0, f'Expected 0 hits after clear, got {info.hits}'
    assert len(cache) == 2

def prop_cache_info_with_lru_eviction(r):
    """Cache info should reflect eviction from LRU cache."""
    cache = LRUCache(maxsize=3)

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    f(1)
    f(2)
    f(3)
    info = f.cache_info()
    assert info.currsize == 3
    f(4)
    f(5)
    info = f.cache_info()
    assert info.currsize == 3
    assert info.misses == 5

def prop_cache_info_with_lru_hit_after_eviction(r):
    """LRU cache should still track hits after eviction."""
    cache = LRUCache(maxsize=2)

    @cached(cache=cache, key=lambda *args, **kwargs: args[0], info=True)
    def f(x):
        return x
    f(1)
    f(2)
    f(3)
    f(1)
    info = f.cache_info()
    assert info.misses == 4, f'Expected 4 misses, got {info.misses}'
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'

def test_prop_counter_tracking_seed0():
    prop_counter_tracking(random.Random(0))

def test_prop_counter_tracking_seed1():
    prop_counter_tracking(random.Random(1))

def test_prop_no_cache_info_true_behavior_seed1():
    prop_no_cache_info_true_behavior(random.Random(1))

def test_prop_lru_cache_with_info_seed0():
    prop_lru_cache_with_info(random.Random(0))

def test_prop_lru_cache_with_info_seed1():
    prop_lru_cache_with_info(random.Random(1))

def test_prop_cache_info_none_cache_info_true_seed0():
    prop_cache_info_none_cache_info_true(random.Random(0))
