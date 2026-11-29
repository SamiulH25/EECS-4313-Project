"""Tests for cachetools.cached decorator - targeting risk points not yet covered."""
from cachetools import *
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
import collections
from collections import OrderedDict
import functools

def reference_cached(cache, key=lambda *args, **kwargs: (type(func).__name__, id(func))):
    """Reference implementation that tracks hits/misses correctly."""
    if cache is None:

        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        wrapper.cache_clear = lambda: None
        wrapper.cache_info = lambda: None
        return wrapper

    def wrapper(*args, **kwargs):
        k = key(*args, **kwargs)
        try:
            result = cache[k]
            return result
        except KeyError:
            pass
        v = func(*args, **kwargs)
        cache[k] = v
        return v
    return wrapper

def test_hit_counter_with_dict_cache_and_info():
    """Test hit counter increments correctly with dict cache and info=True."""
    from cachetools import cached
    cache = {}

    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    func(1)
    info = func.cache_info()
    assert info.misses == 1
    assert info.hits == 0
    func(1)
    info = func.cache_info()
    assert info.misses == 1
    assert info.hits == 1

def test_cache_info_with_custom_key_function():
    """Test cache_info() works with custom key function."""
    from cachetools import cached
    cache = {}

    @cached(cache=cache, info=True, key=lambda x, y: (x, y))
    def func(x, y):
        return x + y
    func(1, 2)
    func(1, 2)
    func(3, 4)
    info = func.cache_info()
    assert info.misses == 2
    assert info.hits == 1
