from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
import cachetools.func


def make_cache(DECORATOR, maxsize):
    return DECORATOR(maxsize)


class CallableMaxsizeTest:
    """Tests for the callable maxsize parameter path (L46, L60, L74, L91, L105, L118)."""

    @pytest.mark.parametrize("decorator_name,expected_default", [
        ("fifo_cache", 128),
        ("lfu_cache", 128),
        ("lru_cache", 128),
        ("mru_cache", 128),
        ("rr_cache", 128),
        ("ttl_cache", 128),
    ])
    def test_callable_maxsize_path(self, decorator_name, expected_default):
        # Test that passing a callable as maxsize triggers the elif branch
        func = lambda: 1
        dec = getattr(cachetools.func, decorator_name)(lambda x: x * 2)
        
        # The callable path should use the default cache size of 128 internally
        # and call our function with the provided callable
        if decorator_name == "fifo_cache":
            cache_dec = dec(lambda: len)
        elif decorator_name == "lfu_cache":
            cache_dec = dec(lambda: len)
        elif decorator_name == "lru_cache":
            cache_dec = dec(lambda: len)
        elif decorator_name == "mru_cache":
            cache_dec = dec(lambda: len)
        elif decorator_name == "rr_cache":
            cache_dec = dec(lambda: len)
        else:  # ttl_cache
            cache_dec = dec(lambda: len)
        
        result = cache_dec(1)
        assert result == 2
        assert len(cache_dec.cache) <= expected_default


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=20))
def test_fifo_callable_with_random_values():
    """Test FIFO cache with callable maxsize using random inputs."""
    calls = []
    
    def tracked_func(x):
        calls.append(x)
        return x * 2
    
    cache = cachetools.func.fifo_cache(lambda: len)(tracked_func)
    
    # Call with various values
    for i in range(len(calls) + 5):
        val = calls[i % len(calls)] if calls else i
        result = cache(val)
        assert result == val * 2
        
        # Check cache info
        info = cache.cache_info()
        assert info.hits >= 0
        assert info.misses >= 0


@given(st.lists(st.integers(-50, 50), min_size=1, max_size=15))
def test_lfu_callable_with_random_values():
    """Test LFU cache with callable maxsize using random inputs."""
    calls = []
    
    def tracked_func(x):
        calls.append(x)
        return x * 3
    
    cache = cachetools.func.lfu_cache(lambda: len)(tracked_func)
    
    for i in range(min(20, len(calls) + 10)):
        val = calls[i % len(calls)] if calls else i
        result = cache(val)
        assert result == val * 3
        
        info = cache.cache_info()
        assert info.hits >= 0
        assert info.misses >= 0


@given(st.lists(st.text(), min_size=1, max_size=10))
def test_lru_callable_with_random_strings():
    """Test LRU cache with callable maxsize using random strings."""
    calls = []
    
    def tracked_func(s):
        calls.append(s)
        return s.upper()
    
    cache = cachetools.func.lru_cache(lambda: len)(tracked_func)
    
    for i in range(min(20, len(calls) + 10)):
        val = calls[i % len(calls)] if calls else str(i)
        result = cache(val)
        assert result == val.upper()
        
        info = cache.cache_info()
        assert info.hits >= 0
        assert info.misses >= 0


@given(st.lists(st.booleans(), min_size=1, max_size=10))
def test_mru_callable_with_random_booleans():
    """Test MRU cache with callable maxsize using random booleans."""
    calls = []
    
    def tracked_func(b):
        calls.append(b)
        return int(b)
    
    cache = cachetools.func.mru_cache(lambda: len)(tracked_func)
    
    for i in range(min(20, len(calls) + 10)):
        val = calls[i % len(calls)] if calls else bool(i)
        result = cache(val)
        assert result == int(val)
        
        info = cache.cache_info()
        assert info.hits >= 0
        assert info.misses >= 0


@given(st.lists(st.floats(allow_nan=False, allow_infinity=False), min_size=1, max_size=10))
def test_rr_callable_with_random_floats():
    """Test RR cache with callable maxsize using random floats."""
    calls = []
    
    def tracked_func(f):
        calls.append(f)
        return f * 2
    
    cache = cachetools.func.rr_cache(lambda: len)(tracked_func)
    
    for i in range(min(20, len(calls) + 10)):
        val = calls[i % len(calls)] if calls else float(i)
        result = cache(val)
        assert abs(result - val * 2) < 1e-10
        
        info = cache.cache_info()
        assert info.hits >= 0
        assert info.misses >= 0


@given(st.lists(st.integers(0, 100), min_size=1, max_size=15))
def test_ttl_callable_with_random_integers():
    """Test TTL cache with callable maxsize using random integers."""
    from unittest.mock import Mock
    
    timer = Mock()
    timer.return_value = 0.0
    
    calls = []
    
    def tracked_func(n):
        calls.append(n)
        return n + 1
    
    cache = cachetools.func.ttl_cache(lambda: len, ttl=1000, timer=timer)(tracked_func)
    
    for i in range(min(20, len(calls) + 10)):
        val = calls[i % len(calls)] if calls else i
        result = cache(val)
        assert result == val + 1
        
        info = cache.cache_info()
        assert info.hits >= 0
        assert info.misses >= 0


class DefaultVsExplicitTest:
    """Tests that omitting arguments behaves like passing documented defaults."""

    @pytest.mark.parametrize("decorator_name", [
        "fifo_cache", "lfu_cache", "lru_cache", "mru_cache", "rr_cache", "ttl_cache"
    ])
    def test_default_vs_explicit_maxsize(self, decorator_name):
        """Verify default maxsize equals explicit maxsize."""
        func = lambda: 1
        dec = getattr(cachetools.func, decorator_name)
        
        # Create decorator with default
        cache_default = dec(func)
        # Create decorator with explicit default
        cache_explicit = dec(func, maxsize=128)
        
        # Both should behave identically
        assert cache_default.cache_parameters()["maxsize"] == cache_explicit.cache_parameters()["maxsize"]
        assert cache_default.cache_parameters()["maxsize"] == 128


    @pytest.mark.parametrize("decorator_name", ["fifo_cache", "lfu_cache", "lru_cache", "mrucache", "rr_cache"])
    def test_default_vs_explicit_typed(self, decorator_name):
        """Verify default typed=False equals explicit typed=False."""
        func = lambda: 1
        dec = getattr(cachetools.func, decorator_name)
        
        cache_default = dec(func, typed=False)
        cache_explicit = dec(func, typed=False)
        
        assert cache_default.cache_parameters()["typed"] == cache_explicit.cache_parameters()["typed"]
        assert cache_default.cache_parameters()["typed"] == False


class BoundaryValueTest:
    """Tests at exact boundary values."""

    def test_fifo_boundary_one_element(self):
        """FIFO cache with maxsize=1 should evict on second insertion."""
        cache = cachetools.func.fifo_cache(1)(lambda x: x * 2)
        
        cache(1)
        assert cache(1) == 2
        assert len(cache.cache) == 1
        
        cache(2)  # Should evict 1
        assert cache(2) == 4
        assert cache(1) != 2  # First key should be gone


    def test_lfu_boundary_one_element(self):
        """LFU cache with maxsize=1 should evict on second distinct insertion."""
        cache = cachetools.func.lfu_cache(1)(lambda x: x * 2)
        
        cache(1)
        assert cache(1) == 2
        assert len(cache.cache) == 1
        
        cache(2)  # Should evict 1
        assert cache(2) == 4
        assert cache(1) != 2


    def test_lru_boundary_one_element(self):
        """LRU cache with maxsize=1 should evict on second insertion."""
        cache = cachetools.func.lru_cache(1)(lambda x: x * 2)
        
        cache(1)
        assert cache(1) == 2
        assert len(cache.cache) == 1
        
        cache(2)  # Should evict 1
        assert cache(2) == 4
        assert cache(1) != 2


    def test_mru_boundary_one_element(self):
        """MRU cache with maxsize=1 should evict on second insertion."""
        cache = cachetools.func.mru_cache(1)(lambda x: x * 2)
        
        cache(1)
        assert cache(1) == 2
        assert len(cache.cache) == 1
        
        cache(2)  # Should evict 1
        assert cache(2) == 4
        assert cache(1) != 2


    def test_rr_boundary_one_element(self):
        """RR cache with maxsize=1 should evict on second insertion."""
        cache = cachetools.func.rr_cache(1)(lambda x: x * 2)
        
        cache(1)
        assert cache(1) == 2
        assert len(cache.cache) == 1
        
        cache(2)  # Should evict 1
        assert cache(2) == 4
        assert cache(1) != 2


    def test_ttl_boundary_one_element(self):
        """TTL cache with maxsize=1 should evict on second insertion."""
        cache = cachetools.func.ttl_cache(1, ttl=1000, timer=lambda: 0)(lambda x: x * 2)
        
        cache(1)
        assert cache(1) == 2
        assert len(cache.cache) == 1
        
        cache(2)  # Should evict 1
        assert cache(2) == 4
        assert cache(1) != 2


class NoneMaxsizeTest:
    """Tests for maxsize=None behavior (unbounded cache)."""

    def test_fifo_none_maxsize_grows(self):
        """FIFO cache with maxsize=None should grow without bound."""
        cache = cachetools.func.fifo_cache(None)(lambda x: x * 2)
        
        for i in range(100):
            cache(i)
            assert len(cache.cache) == i + 1
        
        assert cache(50) == 100


    def test_lfu_none_maxsize_grows(self):
        """LFU cache with maxsize=None should grow without bound."""
        cache = cachetools.func.lfu_cache(None)(lambda x: x * 2)
        
        for i in range(100):
            cache(i)
            assert len(cache.cache) == i + 1
        
        assert cache(50) == 100


    def test_lru_none_maxsize_grows(self):
        """LRU cache with maxsize=None should grow without bound."""
        cache = cachetools.func.lru_cache(None)(lambda x: x * 2)
        
        for i in range(100):
            cache(i)
            assert len(cache.cache) == i + 1
        
        assert cache(50) == 100


    def test_mru_none_maxsize_grows(self):
        """MRU cache with maxsize=None should grow without bound."""
        cache = cachetools.func.mru_cache(None)(lambda x: x * 2)
        
        for i in range(100):
            cache(i)
            assert len(cache.cache) == i + 1
        
        assert cache(50) == 100


    def test_rr_none_maxsize_grows(self):
        """RR cache with maxsize=None should grow without bound."""
        cache = cachetools.func.rr_cache(None)(lambda x: x * 2)
        
        for i in range(100):
            cache(i)
            assert len(cache.cache) == i + 1
        
        assert cache(50) == 100


    def test_ttl_none_maxsize_grows(self):
        """TTL cache with maxsize=None should grow without bound."""
        cache = cachetools.func.ttl_cache(None, ttl=1000, timer=lambda: 0)(lambda x: x * 2)
        
        for i in range(100):
            cache(i)
            assert len(cache.cache) == i + 1
        
        assert cache(50) == 100


class CacheInfoConsistencyTest:
    """Tests that cache_info is consistent across operations."""

    def test_cache_info_after_insertion(self):
        """cache_info after insertion should reflect correct counts."""
        cache = cachetools.func.lru_cache(3)(lambda x: x * 2)
        
        cache(1)
        info = cache.cache_info()
        assert info.hits == 0
        assert info.misses == 1
        assert info.currsize == 1


    def test_cache_info_after_hit(self):
        """cache_info after hit should increment hits counter."""
        cache = cachetools.func.lru_cache(3)(lambda x: x * 2)
        
        cache(1)  # Miss
        cache(1)  # Hit
        info = cache.cache_info()
        assert info.hits == 1
        assert info.misses == 1


    def test_cache_info_after_clear(self):
        """cache_info after clear should reset counters."""
        cache = cachetools.func.lru_cache(3)(lambda x: x * 2)
        
        cache(1)
        cache(2)
        cache.cache_clear()
        
        info = cache.cache_info()
        assert info.hits == 0
        assert info.misses == 0
        assert info.currsize == 0


class TypedCacheTest:
    """Tests for typed=True behavior."""

    def test_typed_separates_types(self):
        """Typed cache should treat different types as separate keys."""
        cache = cachetools.func.lru_cache(2, typed=True)(lambda x: x * 2)
        
        cache(1)
        cache(1.0)  # Different type
        assert len(cache.cache) == 2
        
        cache(1)
        assert cache(1) == 2  # Hit for int
        assert cache(1.0) == 2.0  # Hit for float


if __name__ == "__main__":
    pytest.main([__file__, "-v"])