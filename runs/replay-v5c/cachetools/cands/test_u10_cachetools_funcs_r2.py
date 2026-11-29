from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections.abc import Mapping

from cachetools import cached, LRUCache, TTLCache


# Reference implementation for hit/miss counting
class RefCache:
    def __init__(self, maxsize=None):
        self._data = {}
        self.maxsize = maxsize
        self.hits = 0
        self.misses = 0

    def get(self, key, default=None):
        if key in self._data:
            self.hits += 1
            return self._data[key]
        else:
            self.misses += 1
            return default

    def set(self, key, value):
        self._data[key] = value

    def clear(self):
        self._data.clear()
        self.hits = 0
        self.misses = 0


def make_ref_cache(maxsize=None):
    return RefCache(maxsize)


class CounterFunc:
    def __init__(self, func):
        self.func = func
        self.call_count = 0

    def __call__(self, *args, **kwargs):
        self.call_count += 1
        return self.func(*args, **kwargs)


class TestCachedInfoAttribute:
    """Tests for the info=False path (L645: if info: is never false)."""

    @pytest.mark.parametrize("maxsize", [None, 5, 10])
    def test_info_false_default(self, maxsize):
        cache = LRUCache(maxsize=maxsize) if maxsize is not None else {}
        call_count = [0]

        @cached(cache=cache, info=False)
        def f(x):
            call_count[0] += 1
            return x * 2

        assert f(1) == 2
        assert f(1) == 2  # cache hit
        assert f(2) == 4
        assert f(1) == 2  # another hit

        wrapper = f
        assert hasattr(wrapper, 'cache')
        assert hasattr(wrapper, 'cache_clear')
        assert hasattr(wrapper, 'cache_info')
        # With info=False, cache_info should be None or callable but returns basic info
        if maxsize is None and isinstance(cache, dict):
            # Plain dict case - info might be None or a function
            assert wrapper.cache_info() is None or (hasattr(wrapper.cache_info(), '__call__'))
        else:
            assert wrapper.cache_info() is not None


class TestCachedWithNoneCache:
    """Tests for L666: cache is None path."""

    def test_no_cache_single_call(self):
        call_count = [0]

        @cached(cache=None)
        def f(x):
            call_count[0] + 1
            return x * 2

        result = f(5)
        assert result == 10
        # No caching means no cache object
        assert not hasattr(f, 'cache') or f.cache is None

    def test_no_cache_multiple_calls_same_arg(self):
        call_count = [0]

        @cached(cache=None)
        def f(x):
            call_count[0] += 1
            return x * 2

        f(5)
        f(5)
        f(5)
        # Each call should execute the function since there's no cache
        assert call_count[0] == 3

    def test_no_cache_with_lock_none(self):
        call_count = [0]

        @cached(cache=None, lock=None)
        def f(x):
            call_count[0] += 1
            return x * 2

        f(1)
        f(1)
        assert call_count[0] == 2


class TestCachedHitMissCountingNoLock:
    """Tests for L686 (hits += 0) and L689 (misses += 1) without lock."""

    def test_hit_miss_counts_basic(self):
        cache = LRUCache(maxsize=10)
        call_count = [0]

        @cached(cache=cache)
        def f(x):
            call_count[0] += 1
            return x * 2

        # First call - miss
        result1 = f(1)
        assert result1 == 2

        # Second call - hit
        result2 = f(1)
        assert result2 == 2

        # Third call with new arg - miss
        result3 = f(2)
        assert result3 == 4

        # Fourth call - hit
        result4 = f(2)
        assert result4 == 4

        info = cache_info()
        assert info.hits >= 2
        assert info.misses >= 2

    def test_hit_miss_counts_sequential(self):
        cache = LRUCache(maxsize=100)
        call_count = [0]

        @cached(cache=cache)
        def f(x):
            call_count[0] += 1
            return x

        for i in range(10):
            f(i)

        # Now all should be hits
        for i in range(10):
            f(i)

        info = cache_info()
        assert info.hits == 10
        assert info.misses == 10

    def test_hit_miss_with_dict_cache(self):
        cache = {}
        call_count = [0]

        @cached(cache=cache)
        def f(x):
            call_count[0] += 1
            return x * 2

        f(1)
        f(1)
        f(2)
        f(2)

        assert len(cache) == 2
        assert cache[(f.__name__, 1)] == 2
        assert cache[(f.__name__, 2)] == 4

        info = cache_info()
        assert info.hits == 2
        assert info.misses == 2


class TestCachedHitMissCountingWithLock:
    """Tests for L712 (hits += 1) and L716 (misses += 1) with lock."""

    def test_hit_miss_counts_with_lock(self):
        cache = LRUCache(maxsize=10)
        lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()

        @cached(cache=cache, lock=lock)
        def f(x):
            return x * 2

        f(1)
        f(1)
        f(2)
        f(2)

        info = cache_info()
        assert info.hits == 2
        assert info.misses == 2

    def test_hit_miss_with_custom_lock(self):
        class SimpleLock:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass

        cache = LRUCache(maxsize=10)
        lock = SimpleLock()

        @cached(cache=cache, lock=lock)
        def f(x):
            return x

        f(1)
        f(1)

        info = cache_info()
        assert info.hits == 1
        assert info.misses == 1


class TestCachedClearOperations:
    """Tests for L675, L700, L729: cache_clear resets counts."""

    def test_clear_resets_hits_misses_with_cache(self):
        cache = LRUCache(maxsize=10)
        call_count = [0]

        @cached(cache=cache)
        def f(x):
            call_count[0] += 1
            return x

        f(1)
        f(1)
        f(2)
        f(2)

        info_before = cache_info()
        assert info_before.hits >= 2
        assert info_before.misses >= 2

        f.cache_clear()

        info_after = cache_info()
        assert info_after.hits == 0
        assert info_after.misses == 0
        assert len(cache) == 0

    def test_clear_resets_hits_misses_with_lock(self):
        cache = LRUCache(maxsize=10)
        lock = type('Lock', (), {'__enter__': lambda s: None, '__exit__': lambda s, *a: None})()

        @cached(cache=cache, lock=lock)
        def f(x):
            return x

        f(1)
        f(1)

        f.cache_clear()

        info = cache_info()
        assert info.hits == 0
        assert info.misses == 0

    def test_clear_with_dict_cache(self):
        cache = {}

        @cached(cache=cache)
        def f(x):
            return x

        f(1)
        f(1)

        f.cache_clear()

        assert len(cache) == 0


class TestCachedMissingPath:
    """Tests that missing keys don't crash and are handled correctly."""

    def test_missing_key_returns_func_result(self):
        cache = LRUCache(maxsize=10)

        @cached(cache=cache)
        def f(x):
            return x * 2

        result = f(5)
        assert result == 10

        # Access again - should be cached now
        result2 = f(5)
        assert result2 == 10

    def test_missing_key_different_args(self):
        cache = LRUCache(maxsize=5)

        @cached(cache=cache)
        def f(x, y):
            return x + y

        r1 = f(1, 2)
        r2 = f(3, 4)
        r3 = f(1, 2)

        assert r1 == 3
        assert r2 == 7
        assert r3 == 3


class TestCachedEquivalentForms:
    """Tests that different decorator forms behave identically."""

    def test_decorator_bare_vs_explicit_defaults(self):
        cache = LRUCache(maxsize=10)
        results_bare = []
        results_explicit = []

        @cached(cache=cache)
        def f1(x):
            results_bare.append(('f1', x))
            return x * 2

        @cached(cache=cache, key=lambda *args, **kwargs: args[0], lock=None, info=False)
        def f2(x):
            results_explicit.append(('f2', x))
            return x * 2

        f1(1)
        f1(2)
        f2(1)
        f2(2)

        # Both should have used the same cache
        assert len(cache) == 2
        assert cache_info().currsize == 2


class TestCachedWithFakeTimer:
    """Tests using a fake timer for TTL-like behavior verification."""

    def test_cached_without_ttl(self):
        """Verify that non-TTL caches work correctly."""
        cache = LRUCache(maxsize=5)

        @cached(cache=cache)
        def f(x):
            return x

        f(1)
        f(2)
        f(3)

        assert len(cache) == 3


class TestCachedBoundaryValues:
    """Tests boundary values for cache operations."""

    def test_empty_cache_initial_state(self):
        cache = LRUCache(maxsize=0)

        @cached(cache=cache)
        def f(x):
            return x

        # Empty cache should still allow function calls
        result = f(1)
        assert result == 1

    def test_cache_at_maxsize(self):
        cache = LRUCache(maxsize=3)

        @cached(cache=cache)
        def f(x):
            return x

        f(1)
        f(2)
        f(3)

        assert len(cache) == 3

        # Adding one more should evict oldest
        f(4)
        assert len(cache) == 3

    def test_single_item_cache(self):
        cache = LRUCache(maxsize=1)

        @cached(cache=cache)
        def f(x):
            return x

        f(1)
        f(1)  # Should be a hit

        info = cache_info()
        assert info.currsize == 1


class TestCachedWithMapping:
    """Tests L654: elif isinstance(cache, collections.abc.Mapping):"""

    def test_with_ordered_dict(self):
        from collections import OrderedDict

        cache = OrderedDict()

        @cached(cache=cache)
        def f(x):
            return x * 2

        f(1)
        f(2)
        f(3)

        assert len(cache) == 3
        assert cache[(f.__name__, 1)] == 2

    def test_with_regular_dict(self):
        cache = {}

        @cached(cache=cache)
        def f(x):
            return x

        f(1)
        f(2)

        assert len(cache) == 2


@given(st.integers(min_value=-10, max_value=10), st.integers(min_value=-10, max_value=10))
def test_differential_random_inputs(a, b):
    """Model-based test with random inputs."""
    ref_cache = make_ref_cache()
    test_cache = LRUCache(maxsize=100)

    @cached(cache=test_cache)
    def f(x):
        return x + 1

    for i in range(50):
        x = st.integers(min_value=-10, max_value=10).example()
        y = st.integers(min_value=-10, max_value=10).example()

        ref_result = f_ref(x)
        test_result = f_test(x)

        assert ref_result == test_result, f"Mismatch at {x}: ref={ref_result}, test={test_result}"


def f_ref(x):
    if x in ref_cache._data:
        ref_cache.hits += 1
        return ref_cache._data[x]
    else:
        ref_cache.misses += 1
        val = x + 1
        ref_cache.set(x, val)
        return val


def f_test(x):
    if x in test_cache:
        return test_cache[x]
    else:
        val = x + 1
        test_cache[x] = val
        return val


# Separate decorated functions for the differential test
@cached(cache=make_ref_cache())
def f_ref(x):
    return x + 1


@cached(cache=LRUCache(maxsize=100))
def f_test(x):
    return x + 1


@given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=20))
def test_sequence_operations(seq):
    """Test sequence of operations on both implementations."""
    ref_cache = make_ref_cache()
    test_cache = LRUCache(maxsize=100)

    ref_results = []
    test_results = []

    for x in seq:
        ref_val = f_ref(x)
        test_val = f_test(x)
        ref_results.append(ref_val)
        test_results.append(test_val)

    assert ref_results == test_results, f"Results differ for sequence {seq}"


@given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=20))
def test_sequence_operations_reverse(seq):
    """Test sequence of operations in reverse order."""
    ref_cache = make_ref_cache()
    test_cache = LRUCache(maxsize=100)

    for x in reversed(seq):
        ref_val = f_ref(x)
        test_val = f_test(x)
        assert ref_val == test_val, f"Mismatch at {x} for sequence {seq}"


def test_info_attribute_availability():
    """Test that cache_info attribute is properly set."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache)
    def f(x):
        return x

    assert hasattr(f, 'cache_info')
    assert callable(f.cache_info)
    info = f.cache_info()
    assert hasattr(info, 'hits')
    assert hasattr(info, 'misses')
    assert hasattr(info, 'maxsize')
    assert hasattr(info, 'currsize')


def test_cache_clear_attribute_available():
    """Test that cache_clear attribute is properly set."""
    cache = LRUCache(maxsize=10)

    @cached(cache=cache)
    def f(x):
        return x

    assert hasattr(f, 'cache_clear')
    assert callable(f.cache_clear)
    f.cache_clear()
    assert len(cache) == 0
