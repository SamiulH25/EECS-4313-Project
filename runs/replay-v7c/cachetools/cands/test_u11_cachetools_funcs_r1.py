from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache, cachedmethod, keys


class TestCachedMethodNoLock:
    def test_cache_none_returns_method_result(self):
        """When cache is None, wrapper should call method and return its result."""
        calls = [0]
        
        class Obj:
            @cachedmethod(lambda self: None)
            def get(self, x):
                calls[0] += 1
                return x * 2
        
        obj = Obj()
        assert obj.get(5) == 10
        assert calls[0] == 1
    
    def test_cache_none_called_twice(self):
        """When cache is None, method should be called each time."""
        calls = [0]
        
        class Obj:
            @cachedmethod(lambda self: None)
            def get(self, x):
                calls[0] += 1
                return x
        
        obj = Obj()
        obj.get(5)
        obj.get(5)
        assert calls[0] == 2
    
    def test_cache_valid_cached_result(self):
        """When cache is valid and key exists, should return cached value."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            count = 0
            
            @cachedmethod(lambda self: cache)
            def get(self, x):
                Obj.count += 1
                return x * 3
        
        obj = Obj()
        assert obj.get(5) == 15
        assert obj.get(5) == 15
        assert Obj.count == 1
    
    def test_cache_miss_calls_method(self):
        """When cache miss, should call method and store result."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            count = 0
            
            @cachedmethod(lambda self: cache)
            def get(self, x):
                Obj.count += 1
                return x + 100
        
        obj = Obj()
        assert obj.get(5) == 105
        assert Obj.count == 1
        assert cache[5] == 105
    
    def test_clear_with_none_cache(self):
        """clear() should handle None cache gracefully."""
        class Obj:
            @cachedmethod(lambda self: None)
            def get(self, x):
                return x
        
        obj = Obj()
        # Should not raise when calling clear with None cache
        obj.cache_clear()
    
    def test_decorator_default_key_ignores_self(self):
        """Default key function should ignore self parameter."""
        cache = LRUCache(maxsize=10)
        
        class UnhashableSelf:
            def __init__(self):
                self.data = "unhashable"
            
            def __hash__(self):
                raise TypeError("unhashable")
            
            @cachedmethod(lambda self: cache)
            def get(self, x):
                return x * 2
        
        obj = UnhashableSelf()
        assert obj.get(5) == 10
        assert obj.get(5) == 10  # Should work despite unhashable self


class TestCachedMethodWithLock:
    def test_lock_none_path(self):
        """Test path when lock is None (no locking)."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache, lock=None)
            def get(self, x):
                return x * 2
        
        obj = Obj()
        assert obj.get(5) == 10
        assert obj.get(5) == 10
    
    def test_lock_provided_wraps_correctly(self):
        """Test path when lock is provided."""
        lock_acquired = [False]
        
        class Lock:
            def __init__(self, owner):
                self.owner = owner
                self.acquired = False
            
            def __enter__(self):
                self.acquired = True
                return self
            
            def __exit__(self, *args):
                self.acquired = False
        
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache, lock=lambda self: Lock(self))
            def get(self, x):
                return x * 3
        
        obj = Obj()
        assert obj.get(5) == 15
        assert obj.get(5) == 15
    
    def test_lock_clear_with_lock(self):
        """clear() should use lock when provided."""
        lock_used = [False]
        
        class Lock:
            def __init__(self, owner):
                self.owner = owner
                self.used = False
            
            def __enter__(self):
                self.used = True
                return self
            
            def __exit__(self, *args):
                pass
        
        def make_lock():
            lock = Lock(None)
            lock_used.append(lock)
            return lambda self: lock
        
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache, lock=make_lock())
            def get(self, x):
                return x
        
        obj = Obj()
        obj.cache_clear()
        assert len(lock_used) == 1
        assert lock_used[0].used
    
    def test_cache_none_with_lock(self):
        """When cache is None but lock is provided, should return method result."""
        lock_used = [False]
        
        class Lock:
            def __init__(self, owner):
                self.owner = owner
            
            def __enter__(self):
                lock_used.append(True)
                return self
            
            def __exit__(self, *args):
                pass
        
        class Obj:
            @cachedmethod(lambda self: None, lock=lambda self: Lock(self))
            def get(self, x):
                return x * 2
        
        obj = Obj()
        assert obj.get(5) == 10
    
    def test_clear_with_none_cache_and_lock(self):
        """clear() should not try to use lock if cache is None."""
        lock_used = [False]
        
        class Lock:
            def __enter__(self):
                lock_used.append(True)
                return self
            
            def __exit__(self, *args):
                pass
        
        def make_lock():
            return lambda self: Lock()
        
        class Obj:
            @cachedmethod(lambda self: None, lock=make_lock())
            def get(self, x):
                return x
        
        obj = Obj()
        obj.cache_clear()
        assert len(lock_used) == 0


class TestCacheBoundaryConditions:
    def test_empty_cache_initial_state(self):
        """Cache should start empty."""
        cache = LRUCache(maxsize=5)
        assert len(cache) == 0
    
    def test_cache_maxsize_boundary(self):
        """Cache should respect maxsize boundary."""
        cache = LRUCache(maxsize=3)
        cache[1] = 'a'
        cache[2] = 'b'
        cache[3] = 'c'
        assert len(cache) == 3
        cache[4] = 'd'
        assert len(cache) == 3  # Evicted one item
    
    def test_cache_full_insertion(self):
        """Inserting at full capacity should evict oldest."""
        cache = LRUCache(maxsize=2)
        cache[1] = 'first'
        cache[2] = 'second'
        cache[3] = 'third'
        assert cache[3] == 'third'
        assert 1 not in cache  # First inserted should be evicted


class TestKeyFunctionVariations:
    def test_custom_key_function(self):
        """Custom key function should be used for caching."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache, key=lambda self, x, y: f"{x}_{y}")
            def get(self, x, y):
                return x + y
        
        obj = Obj()
        assert obj.get(1, 2) == 3
        assert obj.get(1, 2) == 3  # Cached
        assert obj.get(1, 3) == 4  # Different key
    
    def test_typedmethodkey(self):
        """Typed method key should include type information."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache, key=keys.typedmethodkey)
            def get(self, x):
                return x * 2
        
        obj = Obj()
        assert obj.get(5) == 10
        assert obj.get(5) == 10


class TestDecoratorForms:
    def test_decorator_bare_form(self):
        """Decorator without parentheses should work."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache)
            def get(self, x):
                return x * 2
        
        obj = Obj()
        assert obj.get(5) == 10
    
    def test_decorator_explicit_args(self):
        """Decorator with explicit arguments should work."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache, key=keys.methodkey)
            def get(self, x):
                return x * 2
        
        obj = Obj()
        assert obj.get(5) == 10
    
    def test_decorator_default_key_explicit(self):
        """Explicit default key should behave same as implicit."""
        cache = LRUCache(maxsize=10)
        
        class Obj1:
            @cachedmethod(lambda self: cache)
            def get(self, x):
                return x
        
        class Obj2:
            @cachedmethod(lambda self: cache, key=keys.methodkey)
            def get(self, x):
                return x
        
        obj1 = Obj1()
        obj2 = Obj2()
        assert obj1.get(5) == obj2.get(5)
        assert obj1.get(5) == obj2.get(5)


class TestMetamorphicConsistency:
    def test_get_set_get_consistency(self):
        """get after set should return same value."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache)
            def get(self, x):
                return x * 2
        
        obj = Obj()
        obj.get(5)  # Compute and cache
        assert obj.get(5) == 10
    
    def test_contains_agrees_with_getitem(self):
        """k in c should agree with c[k] succeeding."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache)
            def get(self, x):
                return x
        
        obj = Obj()
        obj.get(5)
        assert (5 in cache) == True
        assert (5 in cache) == (obj.get(5) is not None)
    
    def test_cache_clear_removes_all_keys(self):
        """Clear should remove all cached entries."""
        cache = LRUCache(maxsize=10)
        
        class Obj:
            @cachedmethod(lambda self: cache)
            def get(self, x):
                return x
        
        obj = Obj()
        obj.get(1)
        obj.get(2)
        obj.get(3)
        obj.cache_clear()
        
        assert 1 not in cache
        assert 2 not in cache
        assert 3 not in cache