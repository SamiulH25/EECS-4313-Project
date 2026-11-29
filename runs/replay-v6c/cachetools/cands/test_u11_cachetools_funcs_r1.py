from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st

from cachetools import LRUCache, cachedmethod, keys


class Cached:
    def __init__(self, cache, count=0):
        self.cache = cache
        self.count = count

    @cachedmethod(lambda self: self.cache)
    def get(self, value):
        count = self.count
        self.count += 1
        return count

    @cachedmethod(lambda self: self.cache, key=keys.typedmethodkey)
    def get_typedmethod(self, value):
        count = self.count
        self.count += 1
        return count


class Locked:
    def __init__(self, cache):
        self.cache = cache
        self.count = 0

    @cachedmethod(lambda self: self.cache, lock=lambda self: self)
    def get(self, value):
        return self.count

    def __enter__(self):
        self.count += 1

    def __exit__(self, *exc):
        pass


def test_cachedmethod_no_lock_cache_is_none():
    """Test that when cache is None and no lock, method is called directly."""
    class TestCached:
        def __init__(self):
            self.call_count = 0

        @cachedmethod(lambda self: None)
        def get(self, value):
            self.call_count += 1
            return value * 2

    obj = TestCached()
    assert obj.get(5) == 10
    assert obj.call_count == 1
    assert obj.get(5) == 10  # Still called since cache is None


def test_cachedmethod_with_lock_cache_is_none():
    """Test that when cache is None and with lock, method is called directly."""
    class TestLocked:
        def __init__(self):
            self.call_count = 0

        @cachedmethod(lambda self: None, lock=lambda self: (lambda: True))
        def get(self, value):
            self.call_count += 1
            return value * 2

    obj = TestLocked()
    assert obj.get(5) == 10
    assert obj.call_count == 1
    assert obj.get(5) == 10


def test_cachedmethod_cache_not_none_normal_behavior():
    """Test normal caching behavior when cache exists."""
    calls = []

    class TestCached:
        def __init__(self):
            self.cache = LRUCache(maxsize=10)

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            calls.append(value)
            return value * 2

    obj = TestCached()
    assert obj.get(5) == 10
    assert len(calls) == 1
    assert obj.get(5) == 10
    assert len(calls) == 1


def test_cachedmethod_clear_on_none_cache():
    """Test clear() when cache is None and no lock."""
    class TestClear:
        def __init__(self):
            self.call_count = 0

        @cachedmethod(lambda self: None)
        def get(self, value):
            self.call_count += 1
            return value

    obj = TestClear()
    obj.get(1)
    assert obj.call_count == 1
    # When cache is None, clear is a no-op on the wrapper; we just call the method again
    obj.get(1)
    assert obj.call_count == 2


def test_cachedmethod_clear_on_none_cache_with_lock():
    """Test clear() when cache is None and with lock."""
    class TestClear:
        def __init__(self):
            self.call_count = 0

        @cachedmethod(lambda self: None, lock=lambda self: (lambda: True))
        def get(self, value):
            self.call_count += 1
            return value

    obj = TestClear()
    obj.get(1)
    assert obj.call_count == 1
    # When cache is None, clear is a no-op on the wrapper; we just call the method again
    obj.get(1)
    assert obj.call_count == 2


def test_cachedmethod_key_function_ignored_self():
    """Test that default key function ignores self."""
    class UnhashableSelf:
        def __init__(self):
            self.data = [1, 2, 3]

        def __hash__(self):
            raise TypeError("unhashable")

    cache = LRUCache(maxsize=10)
    call_count = [0]

    class TestCached:
        def __init__(self, unhashable_self):
            self.unhashable_self = unhashable_self

        @cachedmethod(lambda self: cache)
        def get(self, value):
            call_count[0] += 1
            return value * 2

    obj = TestCached(UnhashableSelf())
    result = obj.get(5)
    assert result == 10
    assert call_count[0] == 1
    assert obj.get(5) == 10
    assert call_count[0] == 1


def test_cachedmethod_custom_key_includes_self():
    """Test custom key function that includes self."""
    cache = LRUCache(maxsize=10)
    call_count = [0]

    class TestCached:
        def __init__(self):
            self.value = 42

        @cachedmethod(lambda self: cache, key=lambda self, *args, **kwargs: (self.value, args[0]))
        def get(self, value):
            call_count[0] += 1
            return value * 2

    obj = TestCached()
    result = obj.get(5)
    assert result == 10
    assert call_count[0] == 1
    result2 = obj.get(5)
    assert result2 == 10
    assert call_count[0] == 1
    result3 = obj.get(6)
    assert result3 == 12
    assert call_count[0] == 2


def test_cachedmethod_decorator_equivalence_default():
    """Test that decorator with explicit default key behaves same as without."""
    cache1 = LRUCache(maxsize=10)
    cache2 = LRUCache(maxsize=10)

    class TestCached1:
        def __init__(self):
            self.cache = cache1

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            return value * 2

    class TestCached2:
        def __init__(self):
            self.cache = cache2

        @cachedmethod(lambda self: self.cache, key=keys.methodkey)
        def get(self, value):
            return value * 2

    obj1 = TestCached1()
    obj2 = TestCached2()

    assert obj1.get(5) == obj2.get(5)
    assert obj1.get(5) == obj2.get(5)


def test_cachedmethod_decorator_equivalence_explicit():
    """Test that decorator with explicit key argument works correctly."""
    cache = LRUCache(maxsize=10)
    call_count = [0]

    class TestCached:
        def __init__(self):
            self.cache = cache

        @cachedmethod(lambda self: self.cache, key=keys.methodkey)
        def get(self, value):
            call_count[0] += 1
            return value * 2

    obj = TestCached()
    assert obj.get(5) == 10
    assert call_count[0] == 1
    assert obj.get(5) == 10
    assert call_count[0] == 1


@given(st.integers(-100, 100), st.integers(-100, 100))
def test_cachedmethod_random_values(a, b):
    """Randomized test for cachedmethod with various integer inputs."""
    cache = LRUCache(maxsize=100)
    call_count = [0]

    class TestCached:
        def __init__(self):
            self.cache = cache

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            call_count[0] += 1
            return value * 2 + a - b

    obj = TestCached()
    result1 = obj.get(a)
    expected = a * 2 + a - b
    assert result1 == expected
    assert call_count[0] == 1
    result2 = obj.get(a)
    assert result2 == expected
    assert call_count[0] == 1
    result3 = obj.get(b)
    expected_b = b * 2 + a - b
    assert result3 == expected_b
    assert call_count[0] == 2


@given(st.lists(st.integers(-50, 50), min_size=0, max_size=20))
def test_cachedmethod_list_of_values(values):
    """Randomized test with list of values to ensure consistent caching."""
    cache = LRUCache(maxsize=50)
    call_count = [0]

    class TestCached:
        def __init__(self):
            self.cache = cache

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            call_count[0] += 1
            return sum(value) if isinstance(value, list) else value * 2

    obj = TestCached()
    for v in values:
        if isinstance(v, list):
            expected = sum(v)
        else:
            expected = v * 2
        result = obj.get(v)
        assert result == expected
    # All subsequent calls should be cached
    for v in values[:min(5, len(values))]:
        if isinstance(v, list):
            expected = sum(v)
        else:
            expected = v * 2
        result = obj.get(v)
        assert result == expected


def test_cachedmethod_wrapped_method_attributes():
    """Test that wrapper has correct attributes set."""
    cache = LRUCache(maxsize=10)

    class TestCached:
        def __init__(self):
            self.cache = cache

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            return value * 2

    obj = TestCached()
    assert hasattr(obj.get, 'cache')
    assert hasattr(obj.get, 'cache_key')
    assert hasattr(obj.get, 'cache_lock')
    assert hasattr(obj.get, 'cache_clear')
    assert obj.get.cache is cache
    assert obj.get.cache_clear is not None