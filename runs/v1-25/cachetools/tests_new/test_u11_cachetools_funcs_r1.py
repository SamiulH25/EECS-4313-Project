import pytest
from cachetools import LRUCache, cachedmethod, keys

class TestCustomKeyFunctions:
    """Test different key functions with cachedmethod."""

    def test_methodkey_ignores_self(self):
        cache = LRUCache(maxsize=10)

        class CachedClass:

            def __init__(self, identity):
                self.identity = identity
                self.cache = cache

            @cachedmethod(lambda self: self.cache, key=keys.methodkey)
            def get(self, value):
                return value + self.identity
        obj1 = CachedClass(10)
        obj2 = CachedClass(20)
        r1 = obj1.get(5)
        r2 = obj2.get(5)
        assert r1 == 15
        assert r2 == 25
        r3 = obj1.get(5)
        assert r3 == 15

class TestBoundaryConditions:
    """Test edge cases and boundary conditions."""

    def test_cache_replacement_on_full(self):
        cache = LRUCache(maxsize=2)
        call_count = [0]

        class CachedClass:

            def __init__(self):
                self.cache = cache

            @cachedmethod(lambda self: self.cache)
            def get(self, value):
                call_count[0] += 1
                return value * 2
        obj = CachedClass()
        obj.get(1)
        obj.get(2)
        assert call_count[0] == 2
        obj.get(1)
        assert call_count[0] == 3, 'LRU should evict old entries'

class TestDefaultArguments:
    """Test that default arguments work correctly."""

    def test_default_key_function_used(self):
        """When no key function is specified, methodkey should be used by default."""
        cache = LRUCache(maxsize=10)

        class CachedClass:

            def __init__(self, identity):
                self.identity = identity
                self.cache = cache

            @cachedmethod(lambda self: self.cache)
            def get(self, value):
                return value + self.identity
        obj1 = CachedClass(10)
        obj2 = CachedClass(20)
        r1 = obj1.get(5)
        r2 = obj2.get(5)
        assert r1 == 15
        assert r2 == 25
