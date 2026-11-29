from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import cached, LRUCache, keys


# Reference model for cache behavior
class RefCache:
    def __init__(self):
        self.store = {}
        self.hits = 0
        self.misses = 0

    def get(self, k):
        if k in self.store:
            self.hits += 1
            return self.store[k]
        self.misses += 1
        raise KeyError(k)

    def set(self, k, v):
        self.store[k] = v

    def clear(self):
        self.store.clear()
        self.hits = 0
        self.misses = 0

    @property
    def size(self):
        return len(self.store)

    def info(self):
        return (self.hits, self.misses, None, self.size)


@given(st.integers(-10, 10), st.integers(-10, 10))
def test_cached_key_hashing(a, b):
    """Test that key function is used correctly."""
    cache = {}
    
    @cached(cache=cache, key=lambda x, y: (x, y))
    def f(x, y):
        return x + y
    
    # Same args should return same result
    assert f(1, 2) == f(1, 2)
    assert f(1, 2) == 3
    
    # Different args should work independently
    assert f(3, 4) == 7
    assert cache[(1, 2)] == 3
    assert cache[(3, 4)] == 7


@given(st.lists(st.integers(), max_size=5))
def test_cached_with_list_cache(seq):
    """Test caching with a plain dict cache."""
    cache = {}
    call_count = [0]
    
    @cached(cache=cache)
    def g(x):
        call_count[0] += 1
        return x * 2
    
    for x in seq:
        result = g(x)
        assert result == x * 2
        assert cache[x] == x * 2
    
    # Second calls should be hits
    for x in seq:
        result = g(x)
        assert result == x * 2
    
    assert call_count[0] == len(set(seq))


@given(st.integers(min_value=0, max_value=100))
def test_cache_info_no_info_flag(n):
    """Test that info=False means no cache_info attribute."""
    cache = {}
    
    @cached(cache=cache, info=False)
    def h(x):
        return x
    
    assert not hasattr(h, 'cache_info')
    assert h(n) == n
    assert cache[n] == n


@given(st.integers(min_value=0, max_value=100))
def test_cache_info_with_info_flag(n):
    """Test that info=True provides cache_info."""
    cache = LRUCache(maxsize=10)
    
    @cached(cache=cache, info=True)
    def i(x):
        return x * 2
    
    h = i.cache_info()
    assert h.hits == 0
    assert h.misses == 0
    assert h.maxsize == 10
    assert h.currsize == 0
    
    # First call should be a miss
    result = i(5)
    assert result == 10
    assert cache[5] == 10
    
    h = i.cache_info()
    assert h.hits == 0
    assert h.misses == 1
    assert h.currsize == 1
    
    # Second call should be a hit
    result = i(5)
    assert result == 10
    h = i.cache_info()
    assert h.hits == 1
    assert h.misses == 1
    assert h.currsize == 1


@given(st.integers(min_value=0, max_value=5))
def test_cache_clear_info_reset(n):
    """Test that cache_clear resets info counters."""
    cache = LRUCache(maxsize=10)
    
    @cached(cache=cache, info=True)
    def j(x):
        return x
    
    # Make some calls to populate cache and generate hits/misses
    for _ in range(5):
        j(n)
    
    h_before = j.cache_info()
    assert h_before.hits >= 0
    assert h_before.misses >= 0
    
    # Clear the cache
    j.cache_clear()
    
    h_after = j.cache_info()
    assert h_after.hits == 0
    assert h_after.misses == 0


@given(st.integers(min_value=0, max_value=5))
def test_wrapper_attributes_exist(n):
    """Test that wrapper has correct attributes."""
    cache = {}
    
    @cached(cache=cache)
    def k(x):
        return x
    
    assert k.cache is cache
    assert k.cache_key == keys.hashkey
    assert k.cache_lock is None
    assert k.cache_clear is not None
    assert k.cache_info is None


@given(st.lists(st.integers(), max_size=3))
def test_differential_dict_cache(seq):
    """Differential test against reference implementation."""
    cache = {}
    
    @cached(cache=cache)
    def ref_func(x):
        return x * 2
    
    ref_model = RefCache()
    
    for x in seq:
        # Call both implementations
        result1 = ref_func(x)
        ref_model.set(x, x * 2)
        
        result2 = ref_model.get(x)
        assert result1 == result2, f"Mismatch at {x}: got {result1}, expected {result2}"
        
        # Verify cache state
        assert cache[x] == x * 2
    
    # Test cache clear
    cache.clear()
    ref_model.clear()
    
    result1 = ref_func(100)
    result2 = ref_model.get(100)
    assert result1 == result2
    assert 100 in cache


@given(st.lists(st.integers(), max_size=3))
def test_differential_lru_cache(seq):
    """Differential test with LRU cache."""
    cache = LRUCache(maxsize=5)
    
    @cached(cache=cache)
    def lru_func(x):
        return x * 3
    
    ref_model = RefCache()
    
    for x in seq:
        result1 = lru_func(x)
        ref_model.set(x, x * 3)
        
        result2 = ref_model.get(x)
        assert result1 == result2
        
        assert cache[x] == x * 3
    
    # Test cache clear
    cache.clear()
    ref_model.clear()
    
    result1 = lru_func(999)
    result2 = ref_model.get(999)
    assert result1 == result2


@given(st.booleans())
def test_default_cache_none_behavior(is_info):
    """Test default behavior when cache=None."""
    call_count = [0]
    
    @cached(info=is_info)
    def default_func(x):
        call_count[0] += 1
        return x
    
    result = default_func(42)
    assert result == 42
    
    # Should have been called once
    assert call_count[0] == 1
    
    # Calling again should still call the function (no cache)
    result = default_func(42)
    assert result == 42
    assert call_count[0] == 2


@given(st.integers(min_value=0, max_value=20))
def test_cache_clear_with_info_true(n):
    """Test cache_clear specifically with info=True."""
    cache = LRUCache(maxsize=10)
    
    @cached(cache=cache, info=True)
    def m(x):
        return x
    
    # Populate cache
    for i in range(3):
        m(i)
    
    h = m.cache_info()
    assert h.currsize == 3
    
    # Clear cache
    m.cache_clear()
    
    h = m.cache_info()
    assert h.hits == 0
    assert h.misses == 0
    assert h.currsize == 0


@given(st.lists(st.integers(), max_size=5))
def test_multiple_functions_shared_cache(seq_a, seq_b):
    """Test multiple functions sharing a cache."""
    shared_cache = {}
    
    @cached(shared_cache, key=lambda x: ('a', x))
    def func_a(x):
        return x * 10
    
    @cached(shared_cache, key=lambda x: ('b', x))
    def func_b(x):
        return x * 100
    
    # Both should work independently
    for x in seq_a:
        assert func_a(x) == x * 10
        assert shared_cache[('a', x)] == x * 10
    
    for x in seq_b:
        assert func_b(x) == x * 100
        assert shared_cache[('b', x)] == x * 100
    
    # Keys should be distinct
    assert ('a', 1) != ('b', 1)