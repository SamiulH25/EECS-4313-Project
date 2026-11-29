"""Tests for cachetools.cached decorator focusing on risk points."""
from cachetools import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from cachetools import cached
from collections import OrderedDict

class SimpleCache:

    def __init__(self, maxsize=None):
        self._data = {}
        self.maxsize = maxsize

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value

    def __contains__(self, key):
        return key in self._data

    def clear(self):
        self._data.clear()

    def setdefault(self, key, default):
        return self._data.setdefault(key, default)

def count_calls(func):
    """Decorator to count calls to wrapped function."""
    calls = []

    def wrapper(*args, **kwargs):
        calls.append((args, kwargs))
        return func(*args, **kwargs)
    wrapper.cached_calls = calls
    return wrapper

@pytest.mark.parametrize('n', [1, 2, 5])
def test_no_cache_info_misses_one_per_call(n):
    """When cache=None and info=True, each call should increment misses by 1, not 2."""

    @cached(cache=None, info=True)
    def foo(x):
        return x * 2
    result1 = foo(1)
    info1 = foo.cache_info()
    assert info1.misses == 1, f'Expected 1 miss after first call, got {info1.misses}'
    result2 = foo(2)
    info2 = foo.cache_info()
    assert info2.misses == 2, f'Expected 2 misses after second call, got {info2.misses}'
    result3 = foo(3)
    info3 = foo.cache_info()
    assert info3.misses == 3, f'Expected 3 misses after third call, got {info3.misses}'

@pytest.mark.parametrize('n', [1, 2])
def test_no_cache_info_clear_resets_to_zero(n):
    """When cache=None and info=True, clear should reset hits and misses to 0, not 1."""

    @cached(cache=None, info=True)
    def foo(x):
        return x * 2
    foo(1)
    foo(2)
    foo.cache_clear()
    info = foo.cache_info()
    assert info.hits == 0, f'Expected 0 hits after clear, got {info.hits}'
    assert info.misses == 0, f'Expected 0 misses after clear, got {info.misses}'

def test_dict_cache_info_hits_increment():
    """When using dict cache with info=True, hits should increment on cache hit."""
    cache = {}

    @cached(cache=cache, info=True)
    def foo(x):
        return x * 2
    result1 = foo(1)
    info1 = foo.cache_info()
    assert info1.misses == 1, f'Expected 1 miss, got {info1.misses}'
    result2 = foo(1)
    info2 = foo.cache_info()
    assert info2.hits == 1, f'Expected 1 hit, got {info2.hits}'
    assert info2.misses == 1, f'Expected 1 miss, got {info2.misses}'
    result3 = foo(1)
    info3 = foo.cache_info()
    assert info3.hits == 2, f'Expected 2 hits, got {info3.hits}'

def test_dict_cache_multiple_keys():
    """When using dict cache with info=True, multiple keys should be tracked."""
    cache = {}

    @cached(cache=cache, info=True)
    def foo(x):
        return x * 2
    foo(1)
    foo(2)
    foo(3)
    info = foo.cache_info()
    assert info.misses == 3, f'Expected 3 misses, got {info.misses}'
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'
    foo(1)
    foo(2)
    info = foo.cache_info()
    assert info.hits == 2, f'Expected 2 hits, got {info.hits}'
    assert info.misses == 3, f'Expected 3 misses, got {info.misses}'

def test_hits_misses_across_clear():
    """Hits and misses should be reset after clear."""
    cache = {}

    @cached(cache=cache, info=True)
    def foo(x):
        return x * 2
    foo(1)
    foo(1)
    foo(2)
    foo(2)
    info_before = foo.cache_info()
    assert info_before.hits == 2
    assert info_before.misses == 2
    foo.cache_clear()
    info_after = foo.cache_info()
    assert info_after.hits == 0
    assert info_after.misses == 0
    foo(3)
    foo(3)
    info_new = foo.cache_info()
    assert info_new.hits == 1
    assert info_new.misses == 1

def test_no_cache_misses_count_correct():
    """When cache=None and info=True, misses should count each call."""

    @cached(cache=None, info=True)
    def foo(x):
        return x * 2
    for i in range(5):
        foo(i)
    info = foo.cache_info()
    assert info.misses == 5, f'Expected 5 misses, got {info.misses}'
    assert info.hits == 0, f'Expected 0 hits, got {info.hits}'
