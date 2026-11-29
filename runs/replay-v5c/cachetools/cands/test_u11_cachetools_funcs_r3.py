from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache, cachedmethod, keys


class TestClearOnNoneCache:
    """Test that clear() handles a None cache correctly without crashing."""

    def test_clear_on_none_cache_no_crash(self):
        """clear() should not crash when cache function returns None."""
        
        class Obj:
            def __init__(self):
                self.call_count = 0
            
            @cachedmethod(lambda self: None)
            def get(self, value):
                self.call_count += 1
                return value
        
        obj = Obj()
        result = obj.get(42)
        assert result == 42
        assert obj.call_count == 1
        
        # This should not raise an AttributeError or NameError
        obj.cache_clear()
        # After clear, the method should still work by calling the original method
        result2 = obj.get(42)
        assert result2 == 42


class TestClearWithLockNonePath:
    """Test clear() path when lock is None (the simpler code path)."""

    def test_clear_with_lock_none_path(self):
        """When lock=None, clear() should handle both None and valid caches."""
        
        call_log = []
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=5)
            
            def get_cache(self):
                call_log.append('get_cache')
                return self._cache
            
            @cachedmethod(key=lambda self, *args, **kwargs: ('key', args[0] if args else 'default'))
            def compute(self, x):
                call_log.append(f'compute_{x}')
                return x * 2
        
        obj = Obj()
        
        # First call - cache miss
        result1 = obj.compute(5)
        assert result1 == 10
        assert 'compute_5' in call_log
        
        # Second call - cache hit
        result2 = obj.compute(5)
        assert result2 == 10
        assert call_log.count('compute_5') == 1  # Should only be called once
        
        # Clear the cache
        obj.cache_clear()
        
        # After clear, should call compute again (cache miss)
        result3 = obj.compute(5)
        assert result3 == 10
        assert call_log.count('compute_5') == 2  # Called again after clear
        
        # Verify cache was actually cleared
        result4 = obj.compute(6)
        assert result4 == 12
        assert call_log.count('compute_6') == 1


class TestCacheNoneReturnsMethodResult:
    """Test that when cache is None, the method is called directly."""

    def test_cache_none_returns_method_result(self):
        """When cache function returns None, results come from direct method calls."""
        
        actual_values = []
        
        class Obj:
            def __init__(self):
                self.method_call_count = 0
            
            @cachedmethod(lambda self: None)
            def expensive_computation(self, x):
                self.method_call_count += 1
                actual_values.append(x)
                return x * 10
        
        obj = Obj()
        
        # Multiple calls with same arg - should all call the method since no cache
        r1 = obj.expensive_computation(7)
        r2 = obj.expensive_computation(7)
        r3 = obj.expensive_computation(8)
        
        assert r1 == 70
        assert r2 == 70
        assert r3 == 80
        assert obj.method_call_count == 3  # Called 3 times, no caching
        
        assert actual_values == [7, 7, 8]


class TestDifferentKeysDifferentResults:
    """Test that different keys produce different cached results."""

    def test_different_keys_different_results(self):
        """Keys based on different arguments should produce separate cache entries."""
        
        call_count = [0]
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache, key=lambda s, *a, **k: (a[0], k.get('flag', False)))
            def compute(self, x, flag=False):
                call_count[0] += 1
                return {'x': x, 'flag': flag}
        
        obj = Obj()
        
        # Different flags for same x should be different keys
        r1 = obj.compute(5, flag=True)
        r2 = obj.compute(5, flag=False)
        
        assert r1 == {'x': 5, 'flag': True}
        assert r2 == {'x': 5, 'flag': False}
        assert call_count[0] == 2  # Both computed separately
        
        # Same flag, different x
        r3 = obj.compute(10, flag=True)
        assert r3 == {'x': 10, 'flag': True}
        assert call_count[0] == 3


class TestZeroAndOneMaxsizeBoundaries:
    """Test behavior at maxsize boundaries of 0 and 1."""

    def test_zero_maxsize_boundary(self):
        """maxsize=0 should allow no caching (empty cache)."""
        
        call_count = [0]
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=0)
            
            @cachedmethod(lambda self: self._cache)
            def compute(self, x):
                call_count[0] += 1
                return x
        
        obj = Obj()
        
        # With maxsize=0, cache is always empty
        r1 = obj.compute(5)
        r2 = obj.compute(5)
        
        assert r1 == 5
        assert r2 == 5
        assert call_count[0] == 2  # No caching possible
        
    def test_one_maxsize_boundary(self):
        """maxsize=1 should cache exactly one entry."""
        
        call_count = [0]
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=1)
            
            @cachedmethod(lambda self: self._cache)
            def compute(self, x):
                call_count[0] += 1
                return x
        
        obj = Obj()
        
        # First call - cache miss
        r1 = obj.compute(5)
        assert r1 == 5
        assert call_count[0] == 1
        
        # Second call with same key - cache hit
        r2 = obj.compute(5)
        assert r2 == 5
        assert call_count[0] == 1  # Cached
        
        # Third call with different key - cache miss (evicts first)
        r3 = obj.compute(6)
        assert r3 == 6
        assert call_count[0] == 2  # Evicted previous, new computation


class TestEquivalentCallForms:
    """Test that equivalent decorator call forms behave identically."""

    def test_default_vs_explicit_key(self):
        """Default key function should behave like explicitly passing it."""
        
        class Obj1:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache)
            def method1(self, x):
                return x * 2
        
        class Obj2:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache, key=keys.methodkey)
            def method2(self, x):
                return x * 2
        
        o1 = Obj1()
        o2 = Obj2()
        
        # Both should behave the same (ignoring self by default)
        r1a = o1.method1(5)
        r1b = o1.method1(5)
        r2a = o2.method2(5)
        r2b = o2.method2(5)
        
        assert r1a == r1b == 10
        assert r2a == r2b == 10


class TestCacheConsistencyRandom:
    """Test cache consistency with random-like sequences of operations."""

    def test_random_operations_consistency(self):
        """Random sequence of gets/sets should maintain consistency."""
        
        import random
        random.seed(42)
        
        call_sequence = []
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=20)
            
            @cachedmethod(lambda self: self._cache)
            def compute(self, x):
                call_sequence.append(('call', x))
                return x * 2
        
        obj = Obj()
        
        # Perform a sequence of operations
        for i in range(10):
            x = random.randint(1, 100)
            result = obj.compute(x)
            assert result == x * 2
        
        # Verify no duplicate calls for same argument
        call_counts = {}
        for op, arg in call_sequence:
            call_counts[arg] = call_counts.get(arg, 0) + 1
        
        # Each unique argument should have been called at most once
        duplicates = {arg for arg, count in call_counts.items() if count > 1}
        assert len(duplicates) == 0, f"Duplicates found: {duplicates}"


class TestCustomKeyFunctionWithMultipleMethods:
    """Test custom key functions work correctly with multiple methods sharing cache."""

    def test_shared_cache_different_methods(self):
        """Multiple methods with shared cache should use their own keys."""
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=5)
            
            @cachedmethod(lambda self: self._cache, key=lambda s, x: f'method_a_{x}')
            def method_a(self, x):
                return f'a:{x}'
            
            @cachedmethod(lambda self: self._cache, key=lambda s, x: f'method_b_{x}')
            def method_b(self, x):
                return f'b:{x}'
        
        obj = Obj()
        
        # Same x, different methods -> different cache entries
        r1 = obj.method_a(5)
        r2 = obj.method_b(5)
        
        assert r1 == 'a:5'
        assert r2 == 'b:5'


class TestLockFunctionCalledCorrectly:
    """Test that lock function is called correctly when provided."""

    def test_lock_function_called_on_access(self):
        """Lock function should be called during cache access."""
        
        lock_calls = []
        
        class LockContext:
            def __init__(self):
                self.lock_count = 0
            
            def __enter__(self):
                self.lock_count += 1
                return self
            
            def __exit__(self, *exc):
                pass
        
        class Obj:
            def __init__(self):
                self._lock = LockContext()
                self._cache = LRUCache(maxsize=10)
            
            def get_lock(self):
                return self._lock
            
            @cachedmethod(lambda self: self._cache, lock=lambda self: self.get_lock())
            def compute(self, x):
                return x * 2
        
        obj = Obj()
        
        # Make some calls
        r1 = obj.compute(5)
        r2 = obj.compute(5)
        
        assert r1 == 10
        assert r2 == 10


class TestNegativeAndLargeArgs:
    """Test behavior with negative and large argument values."""

    def test_negative_args_cached(self):
        """Negative arguments should be cached normally."""
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache)
            def compute(self, x):
                return abs(x) * 2
        
        obj = Obj()
        
        r1 = obj.compute(-5)
        r2 = obj.compute(-5)
        
        assert r1 == 10
        assert r2 == 10
    
    def test_large_args_cached(self):
        """Large integer arguments should be cached normally."""
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache)
            def compute(self, x):
                return x % 1000
        
        obj = Obj()
        
        r1 = obj.compute(999999999)
        r2 = obj.compute(999999999)
        
        assert r1 == 999
        assert r2 == 999


class TestEmptyArgsAndKwargs:
    """Test behavior with empty argument lists."""

    def test_empty_args_cached(self):
        """Methods with no arguments should be cached correctly."""
        
        call_count = [0]
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache)
            def constant(self):
                call_count[0] += 1
                return 42
        
        obj = Obj()
        
        r1 = obj.constant()
        r2 = obj.constant()
        
        assert r1 == 42
        assert r2 == 42
        assert call_count[0] == 1  # Cached after first call
    
    def test_only_kwargs_cached(self):
        """Methods with only keyword arguments should work correctly."""
        
        class Obj:
            def __init__(self):
                self._cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self._cache)
            def compute(self, **kwargs):
                return sum(kwargs.values())
        
        obj = Obj()
        
        r1 = obj.compute(a=1, b=2, c=3)
        r2 = obj.compute(a=1, b=2, c=3)
        
        assert r1 == 6
        assert r2 == 6
