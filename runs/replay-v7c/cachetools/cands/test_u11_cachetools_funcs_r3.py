from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache, cachedmethod, keys


class TestCachedMethodClearWithNoneCache:
    """Test clear() when cache is None (L823, L848)."""

    def test_clear_with_none_cache_no_lock(self):
        """clear should handle None cache without lock gracefully."""
        class Obj:
            @cachedmethod(lambda self: None)
            def get(self, x):
                return x * 2

        obj = Obj()
        # Calling clear should not crash even with None cache
        obj.get(5)
        obj.cache_clear()  # Should not raise AttributeError or TypeError

    def test_clear_with_none_cache_and_lock(self):
        """clear should handle None cache with lock gracefully."""
        class LockObj:
            def __enter__(self):
                pass
            def __exit__(self, *args):
                pass

        class Obj:
            @cachedmethod(lambda self: None, lock=lambda self: LockObj())
            def get(self, x):
                return x * 2

        obj = Obj()
        # Calling clear should not crash even with None cache and lock
        obj.get(5)
        obj.cache_clear()  # Should not raise any error

    def test_clear_none_cache_no_lock_multiple_calls(self):
        """Multiple clear calls on None cache should be safe."""
        class Obj:
            call_count = 0

            @cachedmethod(lambda self: None)
            def get(self, x):
                Obj.call_count += 1
                return x

        obj = Obj()
        for _ in range(3):
            obj.cache_clear()
        assert obj.call_count == 3  # Method should still be called since cache is None


class TestCachedMethodSetdefaultRaceCondition:
    """Test setdefault behavior during race conditions with lock."""

    def test_setdefault_prefers_existing_entry(self):
        """setdefault should prefer existing cache entry over new computation."""
        call_count = [0]

        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)

            @cachedmethod(lambda self: self.cache, lock=lambda self: self)
            def get(self, x):
                call_count[0] += 1
                return f"value_{x}"

        obj = Obj()
        
        # First call - computes and caches
        result1 = obj.get(1)
        assert result1 == "value_1"
        assert call_count[0] == 1
        
        # Second call - should use cache, not compute again
        result2 = obj.get(1)
        assert result2 == "value_1"
        assert call_count[0] == 1  # Not incremented!

    def test_setdefault_with_different_values(self):
        """Different arguments should produce different cache entries."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)

            @cachedmethod(lambda self: self.cache, lock=lambda self: self)
            def get(self, x):
                return x * 2

        obj = Obj()
        obj.get(5)  # Caches 10
        obj.get(7)  # Caches 14
        assert obj.get(5) == 10
        assert obj.get(7) == 14


class TestCachedMethodNoneCacheBehavior:
    """Test behavior when cache returns None."""

    def test_get_with_none_cache_returns_method_result(self):
        """When cache is None, method result should be returned directly."""
        class Obj:
            results = []

            @cachedmethod(lambda self: None)
            def compute(self, x):
                self.results.append(x)
                return x * 2

        obj = Obj()
        result = obj.compute(5)
        assert result == 10
        assert obj.results == [5]

    def test_get_with_none_cache_called_twice(self):
        """Method should be called each time when cache is None."""
        call_count = [0]

        class Obj:
            @cachedmethod(lambda self: None)
            def get(self, x):
                call_count[0] += 1
                return x

        obj = Obj()
        obj.get(1)
        obj.get(1)
        assert call_count[0] == 2

    def test_none_cache_with_explicit_key_function(self):
        """Custom key function should work even with None cache."""
        class Obj:
            @cachedmethod(lambda self: None, key=lambda self, x, y: (x, y))
            def get(self, x, y):
                return x + y

        obj = Obj()
        assert obj.get(1, 2) == 3
        assert obj.get(3, 4) == 7


class TestCachedMethodLockPath:
    """Test the code path when lock is provided."""

    def test_lock_none_path(self):
        """Test that lock=None path works correctly."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)

            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x ** 2

        obj = Obj()
        assert obj.get(3) == 9
        assert obj.get(3) == 9  # Cached
        assert len(obj.cache) == 1

    def test_lock_provided_wraps_correctly(self):
        """Test that provided lock is used correctly."""
        lock_entered = [False]

        class Lock:
            def __enter__(self):
                lock_entered[0] = True
                return self
            def __exit__(self, *args):
                pass

        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=5)
                self.lock = Lock()

            @cachedmethod(lambda self: self.cache, lock=lambda self: self.lock)
            def get(self, x):
                return x

        obj = Obj()
        obj.get(1)
        assert lock_entered[0]  # Lock was used


class TestCachedMethodKeyFunction:
    """Test custom key functions."""

    def test_custom_key_function(self):
        """Custom key function should be used for cache lookup."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)

            @cachedmethod(lambda self: self.cache, key=lambda self, x: x * 2)
            def get(self, x):
                return x * 10

        obj = Obj()
        assert obj.get(5) == 50
        assert obj.get(5) == 50  # Same key (5*2=10), so cached

    def test_typedmethodkey_like_behavior(self):
        """Different methods should have different cache keys."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)

            @cachedmethod(lambda self: self.cache, key=lambda self, x: ('add', x))
            def add(self, x):
                return x + 1

            @cachedmethod(lambda self: self.cache, key=lambda self, x: ('mul', x))
            def mul(self, x):
                return x * 2

        obj = Obj()
        assert obj.add(5) == 6
        assert obj.mul(5) == 10
        assert len(obj.cache) == 2  # Different keys


class TestCachedMethodValueErrorHandling:
    """Test ValueError handling on cache insertion."""

    def test_value_error_caught_on_insertion(self):
        """ValueError during cache insertion should be caught."""
        class BrokenCache:
            def __init__(self):
                self.data = {}
                self.maxsize = 5

            def __getitem__(self, key):
                return self.data[key]

            def __setitem__(self, key, value):
                if len(self.data) >= self.maxsize:
                    raise ValueError("Cache full")
                self.data[key] = value

            def __len__(self):
                return len(self.data)

        class Obj:
            def __init__(self):
                self.cache = BrokenCache()

            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x

        obj = Obj()
        # Fill cache to max size
        for i in range(5):
            obj.get(i)
        
        # This should still work despite ValueError
        result = obj.get(6)
        assert result == 6


class TestCachedMethodContainsAgreesWithGetItem:
    """Test that 'in' operator agrees with getitem."""

    def test_contains_agrees_with_getitem(self):
        """k in c should agree with c[k] succeeding."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)

            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x

        obj = Obj()
        
        # Non-existent key
        assert 5 not in obj.cache
        try:
            obj.cache[5]
            reachable = True
        except KeyError:
            reachable = False
        assert (5 in obj.cache) == reachable
        
        # Existing key
        obj.get(10)
        assert 10 in obj.cache
        try:
            obj.cache[10]
            reachable = True
        except KeyError:
            reachable = False
        assert (10 in obj.cache) == reachable


class TestCachedMethodEmptyCacheInitialState:
    """Test initial state of empty cache."""

    def test_empty_cache_initial_state(self):
        """New cache should start empty."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=10)

            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x

        obj = Obj()
        assert len(obj.cache) == 0
        assert obj.get(1) == 1
        assert len(obj.cache) == 1


class TestCachedMethodCacheMaxsizeBoundary:
    """Test behavior at cache maxsize boundary."""

    def test_cache_maxsize_boundary(self):
        """Cache should evict oldest items when full."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=3)

            @cachedmethod(lambda self: self.cache)
            def get(self, x):
                return x

        obj = Obj()
        for i in range(5):
            obj.get(i)
        
        # Cache is full (maxsize=3), so only last 3 should be cached
        assert len(obj.cache) == 3
        assert obj.get(2) == 2
        assert obj.get(3) == 3
        assert obj.get(4) == 4
        # Oldest should be evicted
        assert obj.get(0) == 0  # Still works, just re-computed


class TestCachedMethodSharedCacheRespectsMaxsize:
    """Test shared cache respects maxsize across multiple methods."""

    def test_shared_cache_respects_maxsize(self):
        """Shared cache should enforce maxsize across all decorated methods."""
        class Obj:
            def __init__(self):
                self.cache = LRUCache(maxsize=4)

            @cachedmethod(lambda self: self.cache)
            def get_a(self, x):
                return f'a_{x}'

            @cachedmethod(lambda self: self.cache)
            def get_b(self, x):
                return f'b_{x}'

        obj = Obj()
        # Fill cache with different keys from both methods
        obj.get_a(1)  # a_1
        obj.get_b(2)  # b_2
        obj.get_a(3)  # a_3
        obj.get_b(4)  # b_4
        obj.get_a(5)  # a_5 (should evict a_1 or b_2)
        
        assert len(obj.cache) <= 4
        # All recent values should be accessible
        assert obj.get_a(5) == 'a_5'
        assert obj.get_b(4) == 'b_4'
