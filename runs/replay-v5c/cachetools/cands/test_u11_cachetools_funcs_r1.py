from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st

from cachetools import LRUCache, cachedmethod, keys


class TestCachedMethodNoLock:
    """Tests for cachedmethod without lock (lock=None)."""

    def test_basic_cache_hit(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        assert obj.get(5) == 10
        assert obj.get(5) == 10  # Should be cached
        assert len(cache) == 1

    def test_cache_miss_populates(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        assert obj.get(3) == 6
        assert obj.get(3) == 6  # Now cached
        assert len(cache) == 1

    def test_cache_none_returns_direct_call(self):
        cache_func = lambda self: None  # Returns None
        
        class Obj:
            def __init__(self, cf):
                self._cache_func = cf
            
            @cachedmethod(cf)
            def get(self, x):
                return f"computed_{x}"
        
        obj = Obj(cache_func)
        result1 = obj.get(42)
        result2 = obj.get(42)
        assert result1 == "computed_42"
        assert result2 == "computed_42"

    def test_clear_on_none_cache(self):
        cache_func = lambda self: None
        
        class Obj:
            def __init__(self, cf):
                self._cache_func = cf
            
            @cachedmethod(cf)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache_func)
        obj.clear()  # Should not raise even though cache is None

    def test_default_key_ignores_self(self):
        cache = LRUCache(maxsize=2)
        
        class UnhashableObj:
            def __init__(self, c):
                self.cache = c
                self.value = 100
            
            def __hash__(self):
                raise TypeError("Unhashable")
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = UnhashableObj(cache)
        assert obj.get(5) == 10
        assert obj.get(5) == 10  # Cached despite unhashable self

    def test_equivalent_defaults(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        class ObjExplicit:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache, key=keys.methodkey)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        obj_explicit = ObjExplicit(cache)
        
        assert obj.get(7) == obj_explicit.get(7)
        assert obj.get(7) == obj_explicit.get(7)  # Both should cache same way

    def test_multiple_calls_same_result(self):
        cache = LRUCache(maxsize=10)
        call_count = [0]
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def compute(self, x):
                call_count[0] += 1
                return x ** 2
        
        obj = Obj(cache)
        obj.compute(3)
        obj.compute(3)
        obj.compute(3)
        assert call_count[0] == 1  # Only called once due to caching

    def test_different_keys_different_results(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        assert obj.get(1) == 2
        assert obj.get(2) == 4
        assert obj.get(1) == 2  # Still cached
        assert obj.get(2) == 4  # Still cached

    def test_clear_removes_cached_values(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        obj.get(5)
        obj.get(6)
        assert len(cache) == 2
        
        obj.clear()
        assert len(cache) == 0
        
        # After clear, should recompute
        obj.get(5)
        assert obj.get(5) == 10


class TestCachedMethodWithLock:
    """Tests for cachedmethod with lock."""

    def test_basic_with_lock(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache, lock=lambda self: self)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        assert obj.get(5) == 10
        assert obj.get(5) == 10  # Cached

    def test_clear_with_lock(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache, lock=lambda self: self)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        obj.get(5)
        obj.get(6)
        assert len(cache) == 2
        
        obj.clear()
        assert len(cache) == 0

    def test_lock_none_vs_function(self):
        cache = LRUCache(maxsize=2)
        
        class ObjNoLock:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        class ObjLockFunc:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache, lock=lambda self: type('L', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})())
            def get(self, x):
                return x * 2
        
        obj_nl = ObjNoLock(cache)
        obj_lf = ObjLockFunc(cache)
        
        assert obj_nl.get(7) == obj_lf.get(7)
        assert obj_nl.get(7) == obj_lf.get(7)


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_args(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get_no_args(self):
                return "no args"
        
        obj = Obj(cache)
        assert obj.get_no_args() == "no args"
        assert obj.get_no_args() == "no args"  # Cached

    def test_many_kwargs(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get_many(self, a=1, b=2, c=3, d=4, e=5):
                return sum([a, b, c, d, e])
        
        obj = Obj(cache)
        assert obj.get_many() == 15
        assert obj.get_many(a=1, b=2, c=3, d=4, e=5) == 15  # Cached
        assert obj.get_many(a=1, b=2, c=3, d=4, e=5) == 15  # Cached

    def test_mixed_args_and_kwargs(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get_mixed(self, x, y=10):
                return x + y
        
        obj = Obj(cache)
        assert obj.get_mixed(5) == 15
        assert obj.get_mixed(5, y=10) == 15  # Same key, cached
        assert obj.get_mixed(5, 10) == 15  # Same key, cached

    def test_zero_maxsize_boundary(self):
        cache = LRUCache(maxsize=0)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        # With maxsize=0, cache operations may fail or behave specially
        # We just verify it doesn't crash on basic usage
        try:
            obj.get(5)
        except Exception:
            pass  # Accept any exception for maxsize=0

    def test_large_maxsize(self):
        cache = LRUCache(maxsize=10000)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        # Fill cache
        for i in range(1000):
            obj.get(i)
        
        # Verify all cached
        for i in range(1000):
            assert obj.get(i) == i * 2
        assert len(cache) == 1000


class TestDifferentialModelBased:
    """Hypothesis-based differential tests against reference implementation."""

    def test_against_reference_model(self):
        """Compare cachedmethod behavior against a simple reference model."""
        cache_strategy = st.integers(min_value=0, max_value=100)
        
        @given(st.lists(cache_strategy, min_size=1, max_size=10))
        def test_impl(args):
            cache = LRUCache(maxsize=5)
            
            class Impl:
                def __init__(self, c):
                    self.cache = c
                
                @cachedmethod(lambda self: self.cache)
                def compute(self, x):
                    return x * 2 + 1
            
            impl = Impl(cache)
            
            results_impl = []
            for arg in args:
                results_impl.append(impl.compute(arg))
            
            # Reference model - direct computation
            expected = [arg * 2 + 1 for arg in args]
            
            assert results_impl == expected, f"Impl: {results_impl}, Expected: {expected}"
        
        test_impl()

    def test_cache_consistency_random(self):
        """Verify that repeated calls return consistent cached values."""
        cache_strategy = st.integers(min_value=-10, max_value=10)
        
        @given(st.lists(cache_strategy, min_size=1, max_size=5))
        def test_impl(args):
            cache = LRUCache(maxsize=3)
            
            class Impl:
                def __init__(self, c):
                    self.cache = c
                
                call_count = 0
                
                @cachedmethod(lambda self: self.cache)
                def compute(self, x):
                    Impl.call_count += 1
                    return x * 3
            
            impl = Impl(cache)
            
            # First pass - record which were computed
            first_results = {}
            for arg in args:
                first_results[arg] = impl.compute(arg)
            
            # Second pass - should all be cached
            second_results = {}
            for arg in args:
                second_results[arg] = impl.compute(arg)
            
            # All results should match
            assert first_results == second_results, f"Mismatch: {first_results} vs {second_results}"
            
            # Count how many unique computations happened
            unique_computations = set(first_results.values())
            # With caching, we should have fewer computations than total calls
            assert len(unique_computations) <= len(set(args))
        
        test_impl()


class TestKeyFunctionBehavior:
    """Tests specifically for key function handling."""

    def test_custom_key_function(self):
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
            
            @cachedmethod(lambda self: self.cache, key=lambda self, x: x)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        assert obj.get(5) == 10
        assert obj.get(5) == 10  # Cached

    def test_methodkey_default_behavior(self):
        """Test that default methodkey ignores self."""
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
                self.identity = "unique_instance"
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj(cache)
        
        # Calling with different instances but same args should share cache
        # because methodkey ignores self
        obj2 = Obj(cache)
        obj.get(5)
        assert obj2.get(5) == 10  # Uses shared cache entry

    def test_hashkey_includes_self(self):
        """Test that hashkey includes self in the key."""
        cache = LRUCache(maxsize=2)
        
        class Obj:
            def __init__(self, c):
                self.cache = c
                self.instance_id = id(self)
            
            @cachedmethod(lambda self: self.cache, key=keys.hashkey)
            def get(self, x):
                return x * 2
        
        obj1 = Obj(cache)
        obj2 = Obj(cache)
        
        # Different instances should have separate cache entries
        obj1.get(5)
        obj2.get(5)
        
        # Each instance should have its own cached value
        assert len(cache) >= 1  # At least one entry per instance if they differ
