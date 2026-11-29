from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import LRUCache, cachedmethod, keys


class TestCachedMethodRiskPoints:
    """Tests targeting risk points in cachedmethod implementation."""

    @pytest.mark.parametrize("lock_value", [None, lambda self: None])
    def test_cache_none_returns_method_result(self, lock_value):
        """Test that when cache is None, method result is returned directly (L807/L830)."""
        class Obj:
            def __init__(self):
                self.cache = None
            
            @cachedmethod(lambda self: self.cache, lock=lock_value)
            def get(self, x):
                return f"result_{x}"
        
        obj = Obj()
        assert obj.get(1) == "result_1"
        assert obj.get(2) == "result_2"

    @pytest.mark.parametrize("lock_value", [None, lambda self: None])
    def test_clear_on_none_cache_does_crash(self, lock_value):
        """Test clear() when cache is None does not crash (L823/L848)."""
        class Obj:
            def __init__(self):
                self.cache = None
            
            @cachedmethod(lambda self: self.cache, lock=lock_value)
            def get(self, x):
                return x
        
        obj = Obj()
        # Should not raise AttributeError or NameError
        obj.clear()  # This should be a no-op when cache is None
        assert obj.get(1) == 1

    @given(st.integers(min_value=-5, max_value=10))
    def test_cache_miss_populates_with_random_args(self, arg):
        """Differential test: cache miss should populate and subsequent call returns cached value."""
        results = []
        
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
                self.call_count = 0
            
            @cachedmethod(lambda self: self.cache)
            def compute(self, *args, **kwargs):
                self.call_count += 1
                if kwargs:
                    kw = {f"kw{arg}": arg}
                    return sum(args) + arg if args else arg
                return arg * 2
        
        obj = Obj()
        # First call - should execute method
        r1 = obj.compute(arg)
        assert obj.call_count == 1
        
        # Second call - should use cache
        r2 = obj.compute(arg)
        assert obj.call_count == 1
        assert r1 == r2

    @given(st.lists(st.integers(), min_size=1, max_size=5))
    def test_multiple_keys_different_results(self, values):
        """Multiple distinct keys must produce distinct cache entries."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=100)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 3
        
        obj = Obj()
        for v in values:
            result = obj.get(v)
            assert result == v * 3

    def test_lock_function_called_correctly(self):
        """When lock is a function, it should be called with self."""
        lock_calls = []
        
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            def make_lock(self):
                def lock(self_obj):
                    lock_calls.append(self_obj)
                    return type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()
                return lock
        
        obj = Obj()
        lock_func = obj.make_lock()
        
        @cachedmethod(lambda self: self.cache, lock=lock_func)
        def get(self, x):
            return x
        
        obj.get(1)
        assert len(lock_calls) >= 1
        assert lock_calls[0] is obj

    @given(st.integers(min_value=0, max_value=20))
    def test_clear_removes_cached_values(self, n):
        """Clear should remove all cached values."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x * 2
        
        obj = Obj()
        for i in range(n):
            obj.get(i)
        
        initial_len = len(obj.cache)
        obj.clear()
        assert len(obj.cache) == 0
        
        # After clear, calls should go to method again
        obj.get(5)
        assert obj.cache[5] == 10

    @pytest.mark.parametrize("maxsize", [0, 1, 5, 100])
    def test_zero_and_one_maxsize(self, maxsize):
        """Boundary tests for maxsize values."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=maxsize)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x
        
        obj = Obj()
        if maxsize == 0:
            # With maxsize=0, cache cannot store anything
            obj.get(1)
            obj.get(2)
            assert len(obj.cache) == 0
        else:
            obj.get(1)
            obj.get(2)
            assert len(obj.cache) == min(2, maxsize)

    @given(st.lists(st.text(), min_size=1, max_size=3))
    def test_string_keys_with_custom_key(self, names):
        """Custom key functions should work correctly."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self.cache, key=keys.typedmethodkey)
            def get(self, name):
                return f"value_of_{name}"
        
        obj = Obj()
        for name in names:
            result = obj.get(name)
            assert result == f"value_of_{name}"

    def test_lock_none_vs_function_equivalence(self):
        """With lock=None and lock=lambda self: None, behavior should be similar."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self.cache)
            def get_none(self, x):
                return x * 2
        
        class Obj2:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self.cache, lock=lambda self: None)
            def get_lock(self, x):
                return x * 2
        
        obj1 = Obj()
        obj2 = Obj2()
        
        obj1.get_none(5)
        obj2.get_lock(5)
        
        assert obj1.cache[5] == 10
        assert obj2.cache[5] == 10

    @given(st.integers(min_value=-10, max_value=10))
    def test_negative_and_large_args(self, x):
        """Cache should handle negative and large arguments."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)
            
            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return abs(x)
        
        obj = Obj()
        result = obj.get(x)
        assert result == abs(x)