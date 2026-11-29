"""Tests for cachetools.cachedmethod decorator - risk points and edge cases."""
from cachetools import *
from cachetools import cachedmethod, keys, TTLCache
import functools
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st

def make_ref_cache():
    """Simple reference cache implementation."""
    cache = {}

    def get(k):
        return cache.get(k)

    def setitem(k, v):
        cache[k] = v

    def clear():
        cache.clear()

    def __contains__(k):
        return k in cache
    return (cache, get, setitem, clear, __contains__)

def prop_cachedmethod_none_cache_clear(r):
    """When cache function returns None, clear should not crash."""
    import random
    call_count = [0]

    class TestClass:

        def __init__(self):
            self.call_count = 0

        def method(self, *args):
            self.call_count += 1
            return sum(args)

    @cachedmethod(lambda self: None)
    def wrapped_method(self, *args):
        return self.method(*args)
    obj = TestClass()
    result = wrapped_method(obj, 1, 2, 3)
    assert result == 6
    wrapped_method.cache_clear(obj)
    result = wrapped_method(obj, 4, 5)
    assert result == 9

def prop_cachedmethod_cache_clear_preserves_none_cache(r):
    """Clear should preserve the None cache state."""
    import random

    class TestClass:

        def __init__(self):
            self.call_count = 0

        def method(self, *args):
            self.call_count += 1
            return sum(args)

    @cachedmethod(lambda self: None)
    def wrapped_method(self, *args):
        return self.method(*args)
    obj = TestClass()
    wrapped_method(obj, 1)
    wrapped_method.cache_clear(obj)
    assert wrapped_method.cache(obj) is None

def prop_cachedmethod_default_key_ignores_self(r):
    """Default key function should ignore self argument."""
    import random

    class TestClass:

        def __init__(self, value):
            self.value = value

        def method(self, x):
            return x * 2

    @cachedmethod(keys.methodkey)
    def wrapped_method(self, x):
        return self.method(x)
    obj1 = TestClass(100)
    obj2 = TestClass(200)
    wrapped_method(obj1, 5)
    wrapped_method(obj2, 5)
    result1 = wrapped_method(obj1, 5)
    result2 = wrapped_method(obj2, 5)
    assert result1 == 10
    assert result2 == 10

def prop_cachedmethod_cache_with_lock(r):
    """Cache with lock should work correctly."""
    import random
    cache = {}
    lock_acquired = []

    def get_cache(self):
        return cache

    def get_lock(self):

        class Lock:

            def __init__(self, lock_acquired):
                self.lock_acquired = lock_acquired

            def __enter__(self):
                self.lock_acquired.append(1)
                return self

            def __exit__(self, *args):
                pass
        return Lock(lock_acquired)
    call_count = [0]

    class TestClass:

        def method(self, x):
            call_count[0] += 1
            return x * 2

    @cachedmethod(get_cache, lock=get_lock)
    def wrapped_method(self, x):
        return self.method(x)
    obj = TestClass()
    result1 = wrapped_method(obj, 5)
    assert result1 == 10
    assert call_count[0] == 1
    result2 = wrapped_method(obj, 5)
    assert result2 == 10
    assert call_count[0] == 1
    wrapped_method.cache_clear(obj)
    assert len(cache) == 0

def prop_cachedmethod_cache_none_with_lock(r):
    """Cache function returning None with lock should work."""
    import random
    lock_acquired = []

    def get_cache(self):
        return None

    def get_lock(self):

        class Lock:

            def __init__(self, lock_acquired):
                self.lock_acquired = lock_acquired

            def __enter__(self):
                self.lock_acquired.append(1)
                return self

            def __exit__(self, *args):
                pass
        return Lock(lock_acquired)
    call_count = [0]

    class TestClass:

        def method(self, x):
            call_count[0] += 1
            return x * 2

    @cachedmethod(get_cache, lock=get_lock)
    def wrapped_method(self, x):
        return self.method(x)
    obj = TestClass()
    result = wrapped_method(obj, 5)
    assert result == 10
    assert call_count[0] == 1
    wrapped_method.cache_clear(obj)

def test_cachedmethod_clear_with_none_cache():
    """Clear should handle None cache gracefully."""
    call_count = [0]

    class TestClass:

        def method(self, x):
            call_count[0] += 1
            return x

    @cachedmethod(lambda self: None)
    def wrapped(self, x):
        return self.method(x)
    obj = TestClass()
    wrapped(obj, 1)
    wrapped.cache_clear(obj)
    result = wrapped(obj, 2)
    assert result == 2

def test_cachedmethod_clear_with_lock_and_none_cache():
    """Clear with lock should handle None cache."""
    lock_acquired = []

    def get_cache(self):
        return None

    def get_lock(self):

        class Lock:

            def __enter__(self):
                lock_acquired.append(1)
                return self

            def __exit__(self, *args):
                pass
        return Lock()

    class TestClass:

        def method(self, x):
            return x

    @cachedmethod(get_cache, lock=get_lock)
    def wrapped(self, x):
        return self.method(x)
    obj = TestClass()
    wrapped(obj, 1)
    wrapped.cache_clear(obj)

def test_cachedmethod_cache_clear_after_hits():
    """Clear should work after cache hits."""
    cache = {}

    def get_cache(self):
        return cache

    class TestClass:

        def method(self, x):
            return x * 2

    @cachedmethod(get_cache)
    def wrapped(self, x):
        return self.method(x)
    obj = TestClass()
    wrapped(obj, 5)
    wrapped(obj, 10)
    assert len(cache) == 2
    wrapped.cache_clear(obj)
    assert len(cache) == 0
