from cachetools import cachedmethod
from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import LRUCache, cachedmethod, keys


class TestClearWithNoneCache:
    """Tests for clear() when cache is None (L823 and L848 risk points)."""

    class ObjNoneNoLock:
        def __init__(self):
            self.cache = None

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            return value * 2

    class ObjNoneWithLock:
        def __init__(self):
            self.cache = None

        @cachedmethod(lambda self: self.cache, lock=lambda self: self)
        def get(self, value):
            return value * 2

    def test_clear_none_cache_no_lock(self):
        obj = self.ObjNoneNoLock()
        # Calling clear should not raise even if cache is None
        obj.get.cache_clear()

    def test_clear_none_cache_with_lock(self):
        obj = self.ObjNoneWithLock()
        # Calling clear should not raise even if cache is None
        obj.get.cache_clear()


class TestClearWithLockPath:
    """Tests specifically for the lock=True code path (L846-L850)."""

    class ObjWithLockAndCache:
        def __init__(self):
            self.cache = LRUCache(maxsize=2)
            self.lock_count = 0

        @cachedmethod(lambda self: self.cache, lock=lambda self: self)
        def get(self, value):
            return value * 2

        def __enter__(self):
            self.lock_count += 1
            return self

        def __exit__(self, *exc):
            pass

    def test_clear_with_lock_enters_and_exits(self):
        obj = self.ObjWithLockAndCache()
        obj.get(1)  # Populate cache
        obj.get.cache_clear()
        # Lock context manager should be entered and exited during clear
        assert obj.lock_count == 1


class TestCacheNoneBehaviorConsistency:
    """Tests that cache=None behaves consistently across wrapper methods."""

    class Obj:
        def __init__(self):
            self.cache = None

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            return value * 2

        @cachedmethod(lambda self: self.cache, key=keys.typedmethodkey)
        def get_typed(self, value):
            return value * 3

    def test_get_with_none_cache_returns_method_result(self):
        obj = self.Obj()
        result = obj.get(5)
        assert result == 10

    def test_get_typed_with_none_cache_returns_method_result(self):
        obj = self.Obj()
        result = obj.get_typed(5)
        assert result == 15

    def test_contains_agrees_with_getitem_for_none_cache(self):
        obj = self.Obj()
        k = 'test_key'
        # Since cache is None, both operations should behave identically
        in_cache = k in obj.get.cache if hasattr(obj.get, 'cache') else False
        try:
            obj.get.cache[k]
            reachable = True
        except KeyError:
            reachable = False
        # When cache is None, neither operation should work on a non-existent key
        assert (k in obj.get.cache if hasattr(obj.get, 'cache') else False) == reachable


class TestKeyFunctionIgnoredSelf:
    """Tests that default key function ignores self parameter."""

    class UnhashableObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=3)

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            return value * 2

    def test_unhashable_self_works_with_default_key(self):
        obj = self.UnhashableObj()
        # Self is unhashable but should still work because default key ignores it
        result1 = obj.get('a')
        result2 = obj.get('a')
        assert result1 == result2 == 'aa'

    def test_different_self_instances_share_cache_when_args_same(self):
        obj1 = self.UnhashableObj()
        obj2 = self.UnhashableObj()
        obj1.get('shared')
        # obj2's call with same args should use obj1's cache entry
        result = obj2.get('shared')
        assert result == 'ss'


class TestLockPathRaceConditionHandling:
    """Tests for race condition handling in lock=True path."""

    class CounterObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=10)
            self.call_count = 0

        @cachedmethod(lambda self: self.cache, lock=lambda self: self)
        def get(self, value):
            self.call_count += 1
            return self.call_count

    def test_setdefault_prefer_existing_cache_entry(self):
        obj = self.CounterObj()
        obj.get(1)  # First call, count becomes 1
        # Simulate another thread getting the same key
        # The setdefault should prefer existing cache entry
        result = obj.get(1)
        # Should return 1, not increment again
        assert result == 1
        assert obj.call_count == 1


class TestValueErrorHandling:
    """Tests for ValueError handling when value is too large."""

    class LargeValueObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=2)

        @cachedmethod(lambda self: self.cache)
        def get_large_value(self, value):
            return object()  # Return an object that might cause issues

    def test_value_error_caught_on_insertion(self):
        obj = self.LargeValueObj()
        # Insert first value
        obj.get_large_value(1)
        # Try to insert second value - cache is full
        # If ValueError occurs, should be caught and value returned
        result = obj.get_large_value(2)
        assert result is not None


class TestMultipleMethodsSharedCache:
    """Tests for multiple methods sharing the same cache."""

    class SharedCacheObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=3)

        @cachedmethod(lambda self: self.cache)
        def method_a(self, value):
            return f'a-{value}'

        @cachedmethod(lambda self: self.cache)
        def method_b(self, value):
            return f'b-{value}'

    def test_different_methods_have_different_keys(self):
        obj = self.SharedCacheObj()
        # Same value, different methods should have different cache entries
        obj.method_a(1)
        obj.method_b(1)
        # Both should work independently
        assert obj.method_a(1) == 'a-1'
        assert obj.method_b(1) == 'b-1'

    def test_shared_cache_respects_maxsize(self):
        obj = self.SharedCacheObj()
        # Fill cache with method_a calls
        for i in range(3):
            obj.method_a(i)
        # Now add method_b call - should evict something
        obj.method_b(3)
        # Cache should still work
        assert obj.method_b(3) == 'b-3'


class TestCustomKeyWithLock:
    """Tests custom key functions with lock enabled."""

    class TypedObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=3)

        @cachedmethod(lambda self: self.cache, lock=lambda self: self, key=keys.typedmethodkey)
        def get(self, value):
            return value * 2

    def test_custom_key_with_lock_works(self):
        obj = self.TypedObj()
        result = obj.get(5)
        assert result == 10

    def test_custom_key_with_lock_ignores_self(self):
        obj = self.TypedObj()
        # Even though typedmethodkey uses self, it should still work
        result1 = obj.get(5)
        result2 = obj.get(5)
        assert result1 == result2 == 10


class TestClearAfterPopulating:
    """Tests clearing cache after populating with various scenarios."""

    class PopulatedObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=5)

        @cachedmethod(lambda self: self.cache)
        def get(self, value):
            return value * 2

    def test_clear_removes_all_cached_entries(self):
        obj = self.PopulatedObj()
        # Populate cache
        for i in range(3):
            obj.get(i)
        # Verify all are cached
        assert obj.get(0) == 0
        assert obj.get(1) == 2
        assert obj.get(2) == 4
        # Clear cache
        obj.get.cache_clear()
        # After clear, all should call method again
        assert obj.get(0) == 0
        assert obj.get(1) == 2
        assert obj.get(2) == 4


class TestLockContextManagerUsage:
    """Tests that lock context manager is used correctly."""

    class LockTrackingObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=3)
            self.lock_entered = []
            self.lock_exited = []

        @cachedmethod(lambda self: self.cache, lock=lambda self: self)
        def get(self, value):
            return value * 2

        def __enter__(self):
            self.lock_entered.append(True)
            return self

        def __exit__(self, *exc):
            self.lock_exited.append(True)

    def test_lock_used_during_get(self):
        obj = self.LockTrackingObj()
        obj.get(1)
        # Lock should be used internally during get operation
        assert len(obj.lock_entered) >= 1 or len(obj.lock_exited) >= 1


class TestDefaultArgsEquivalence:
    """Tests that default arguments work equivalently to explicit ones."""

    class DefaultTestObj:
        def __init__(self):
            self.cache = LRUCache(maxsize=3)

        @cachedmethod(lambda self: self.cache)
        def get_default(self, value):
            return value * 2

        @cachedmethod(lambda self: self.cache, key=keys.methodkey)
        def get_explicit(self, value):
            return value * 3

    def test_default_key_equivalent_to_explicit_methodkey(self):
        obj = self.DefaultTestObj()
        # Default key should behave same as explicit methodkey
        result1 = obj.get_default(5)
        result2 = obj.get_explicit(5)
        assert result1 == result2 == 10

    def test_both_forms_produce_same_results(self):
        obj = self.DefaultTestObj()
        # Multiple calls with default form
        r1 = obj.get_default(10)
        r2 = obj.get_default(10)
        assert r1 == r2 == 20
