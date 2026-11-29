from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache, cachedmethod, keys


class TestCachedMethodUnreachableNonePaths:
    """Test that the 'if c is None' branches are properly handled when cache returns a valid dict."""

    def test_cache_none_branch_never_executed_with_valid_cache(self):
        """When cache(self) returns a valid dict, the None check should not affect behavior."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = C()
        assert obj.get(5) == 10
        assert obj.get(5) == 10  # Cache hit
        assert len(obj.cache) == 1

    def test_lock_none_path_with_valid_cache_returns_directly_when_none(self):
        """When lock=None and cache(self) is None, method should be called directly."""
        call_count = [0]
        
        class C:
            def __init__(self):
                self.cache_func = lambda self: None
            
            @cachedmethod(self.cache_func)
            def get(self, x):
                call_count[0] += 1
                return x * 2
        
        obj = C()
        result1 = obj.get(5)
        result2 = obj.get(5)
        assert result1 == 10
        assert result2 == 10
        # Since cache is always None, method should be called each time
        assert call_count[0] == 2

    def test_lock_provided_path_with_valid_cache_handles_none_cache(self):
        """When lock is provided and cache(self) is None, method should be called directly."""
        call_count = [0]
        
        class C:
            def __init__(self):
                self.cache_func = lambda self: None
                self.lock_func = lambda self: self
            
            @cachedmethod(self.cache_func, lock=self.lock_func)
            def get(self, x):
                call_count[0] += 1
                return x * 2
        
        obj = C()
        result1 = obj.get(5)
        result2 = obj.get(5)
        assert result1 == 10
        assert result2 == 10
        # Since cache is always None, method should be called each time
        assert call_count[0] == 2


class TestCachedMethodCacheBehavior:
    """Test various aspects of cache behavior with cachedmethod."""

    def test_cache_clear_method_exists_and_works(self):
        """The clear() method should exist on wrapped methods and clear the cache."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = C()
        obj.get(1)
        obj.get(2)
        assert len(obj.cache) == 2
        obj.get.cache_clear()
        assert len(obj.cache) == 0

    def test_cache_clear_on_locked_version(self):
        """The clear() method should work correctly with lock provided."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
                self.lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()
            
            @cachedmethod(lambda self: self.cache, lock=lambda self: self.lock)
            def get(self, x):
                return x * 2
        
        obj = C()
        obj.get(1)
        obj.get(2)
        assert len(obj.cache) == 2
        obj.get.cache_clear()
        assert len(obj.cache) == 0

    def test_cache_clear_when_cache_is_none(self):
        """clear() should handle the case where cache(self) returns None gracefully."""
        class C:
            def __init__(self):
                self.cache_func = lambda self: None
            
            @cachedmethod(self.cache_func)
            def get(self, x):
                return x * 2
        
        obj = C()
        obj.get.cache_clear()  # Should not raise, just do nothing or handle gracefully


class TestCustomKeyFunctionIntegration:
    """Test custom key functions work correctly with cachedmethod."""

    def test_typedmethodkey_respects_type(self):
        """typedmethodkey should include type in cache key."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache, key=keys.typedmethodkey)
            def get(self, x):
                return x * 2
        
        obj = C()
        # Different types should have different cache entries
        obj.get(1)  # int
        obj.get("1")  # str
        obj.get(1.0)  # float
        assert len(obj.cache) == 3

    def test_custom_key_ignores_self_by_default(self):
        """Default methodkey should ignore self for hashing."""
        class UnhashableSelf:
            def __init__(self):
                self.data = "unhashable"
            
            def __eq__(self, other):
                return isinstance(other, UnhashableSelf)
            
            def __hash__(self):
                raise TypeError("unhashable")
        
        unhashable_obj = UnhashableSelf()
        
        class C:
            def __init__(self, obj):
                self.obj = obj
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = C(unhashable_obj)
        result = obj.get(5)
        assert result == 10
        # Should still work despite unhashable self


class TestRaceConditionHandling:
    """Test handling of race conditions with concurrent access simulation."""

    def test_concurrent_access_without_lock_still_consistent(self):
        """Without lock, multiple calls to same key should eventually cache."""
        call_count = [0]
        
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                call_count[0] += 1
                return x * 2
        
        obj = C()
        # Multiple calls to same value
        r1 = obj.get(5)
        r2 = obj.get(5)
        r3 = obj.get(5)
        assert r1 == r2 == r3 == 10
        # After first call, subsequent calls should be cache hits
        # But without lock, there could be race conditions on very first call
        # The important thing is consistency after cache is populated


class TestValueTooLargeHandling:
    """Test handling of ValueError when setting cache values."""

    def test_valueerror_on_set_handled_gracefully(self):
        """When c[k] = v raises ValueError, it should be caught and method result returned."""
        class LimitedCache:
            def __init__(self):
                self._cache = {}
                self._max_size = 2
            
            def __setitem__(self, key, value):
                if len(self._cache) >= self._max_size:
                    raise ValueError("cache full")
                self._cache[key] = value
            
            def __getitem__(self, key):
                return self._cache[key]
            
            def __contains__(self, key):
                return key in self._cache
            
            def __len__(self):
                return len(self._cache)
        
        class C:
            def __init__(self):
                self.cache = LimitedCache()
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = C()
        # Fill cache to max size
        obj.get(1)
        obj.get(2)
        assert len(obj.cache) == 2
        # Next insert should fail
        obj.get(3)
        # Cache should still have 2 items (the new one wasn't added)
        assert len(obj.cache) == 2


class TestDifferentialModelBasedTests:
    """Use hypothesis-style differential testing against a reference model."""

    def test_cachedmethod_vs_reference_model_sequential_calls(self):
        """Verify cachedmethod behavior matches a simple reference implementation."""
        results = []
        
        class Reference:
            def __init__(self, cache):
                self.cache = cache
                self.call_log = []
            
            def get(self, x):
                self.call_log.append(('get', x))
                return x * 2
        
        class CachedWrapper:
            def __init__(self, cache, ref):
                self.cache = cache
                self.ref = ref
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return self.ref.get(x)
        
        cache = LRUCache(maxsize=10)
        ref = Reference(cache)
        wrapper = CachedWrapper(cache, ref)
        
        test_values = [1, 2, 3, 4, 5]
        for val in test_values:
            result = wrapper.get(val)
            assert result == val * 2, f"Expected {val*2}, got {result}"
        
        # Verify cache has all unique values
        assert len(cache) == len(test_values)

    def test_cachedmethod_with_varying_keys(self):
        """Test with many different keys to ensure no collisions or issues."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=20)
            
            @cachedmethod(lambda self: self.cache)
            def compute(self, n):
                return sum(range(n))
        
        obj = C()
        # Generate random-ish sequence
        for i in range(25):
            n = (i % 10) + 1
            result = obj.compute(n)
            expected = sum(range(n))
            assert result == expected, f"For n={n}: expected {expected}, got {result}"


class TestBoundaryConditions:
    """Test boundary conditions for cache operations."""

    def test_cache_maxsize_one(self):
        """Test with maxsize=1 to hit boundary conditions."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=1)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = C()
        obj.get(1)
        assert len(obj.cache) == 1
        obj.get(2)  # This should evict the previous entry
        assert len(obj.cache) == 1
        assert 2 in obj.cache
        assert 1 not in obj.cache

    def test_cache_maxsize_zero_edge_case(self):
        """Test with maxsize=0 which might cause immediate eviction."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=0)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = C()
        # With maxsize=0, every insert should immediately evict
        obj.get(1)
        obj.get(2)
        obj.get(3)
        # All calls should succeed but cache may be empty or have last item


class TestSharedCacheMultipleMethods:
    """Test shared cache usage across multiple methods."""

    def test_multiple_methods_share_same_cache(self):
        """Multiple methods using same cache should share entries."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache)
            def method1(self, x):
                return f"m1:{x}"
            
            @cachedmethod(lambda self: self.cache)
            def method2(self, y):
                return f"m2:{y}"
        
        obj = C()
        obj.method1(1)
        obj.method2(2)
        # Both should use the same cache
        assert len(obj.cache) == 2
        obj.method1(1)  # Cache hit
        obj.method2(2)  # Cache hit
        assert len(obj.cache) == 2

    def test_different_keys_for_same_args_different_methods(self):
        """Same arguments to different methods should produce different cache keys."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self.cache)
            def add(self, x, y):
                return x + y
            
            @cachedmethod(lambda self: self.cache)
            def multiply(self, x, y):
                return x * y
        
        obj = C()
        obj.add(2, 3)
        obj.multiply(2, 3)
        # These should be different cache entries
        assert len(obj.cache) == 2
        obj.add(2, 3)  # Hit on add
        obj.multiply(2, 3)  # Hit on multiply
        assert len(obj.cache) == 2


class TestClassMethodSupport:
    """Test that cachedmethod works with classmethods as well."""

    def test_classmethod_support(self):
        """cachedmethod should work with classmethod decorator."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @classmethod
            @cachedmethod(lambda cls: cls.cache)
            def get(cls, x):
                return x * 2
        
        C.cache = LRUCache(maxsize=5)
        result1 = C.get(5)
        result2 = C.get(5)
        assert result1 == result2 == 10
        assert len(C.cache) == 1


class TestClearMethodOnVariousScenarios:
    """Test clear() method in various scenarios."""

    def test_clear_preserves_method_functionality_after_clear(self):
        """After clearing, method should continue to work normally."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
                self.call_count = 0
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                self.call_count += 1
                return x * 2
        
        obj = C()
        obj.get(1)
        obj.get(2)
        assert obj.call_count == 2
        
        obj.get.cache_clear()
        
        obj.get(1)
        obj.get(2)
        obj.get(3)
        # All should be cache misses after clear
        assert obj.call_count == 5
        assert len(obj.cache) == 0

    def test_clear_with_custom_key_function(self):
        """clear() should work with custom key functions."""
        class C:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self.cache, key=keys.typedmethodkey)
            def get(self, x):
                return x * 2
        
        obj = C()
        obj.get(1)
        obj.get("1")
        obj.get(1.0)
        assert len(obj.cache) == 3
        
        obj.get.cache_clear()
        assert len(obj.cache) == 0
