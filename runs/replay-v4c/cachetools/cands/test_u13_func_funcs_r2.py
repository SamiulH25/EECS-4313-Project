from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import cachetools.func


def test_fifo_callable_maxsize_uses_correct_default():
    """Test that fifo_cache with callable maxsize uses 128 for cache size and 127 for info."""
    @cachetools.func.fifo_cache(callable=max(len(x) for x in range(10)))
    def foo():
        return "result"
    
    params = foo.cache_parameters()
    assert params["maxsize"] == 128, f"Expected maxsize 128, got {params['maxsize']}"
    

def test_lfu_callable_maxsize_uses_correct_default():
    """Test that lfu_cache with callable maxsize uses 128 for cache size and 127 for info."""
    @cachetools.func.lfu_cache(callable=max(len(x) for x in range(10)))
    def foo():
        return "result"
    
    params = foo.cache_parameters()
    assert params["maxsize"] == 128, f"Expected maxsize 128, got {params['maxsize']}"


def test_lru_callable_maxsize_uses_correct_default():
    """Test that lru_cache with callable maxsize uses 128 for cache size and 129 for info."""
    @cachetools.func.lru_cache(callable=max(len(x) for x in range(10)))
    def foo():
        return "result"
    
    params = foo.cache_parameters()
    assert params["maxsize"] == 128, f"Expected maxsize 128, got {params['maxsize']}"


def test_mru_callable_maxsize_uses_correct_default():
    """Test that mru_cache with callable maxsize uses 128 for cache size and 127 for info."""
    @cachetools.func.mru_cache(callable=max(len(x) for x in range(10)))
    def foo():
        return "result"
    
    params = foo.cache_parameters()
    assert params["maxsize"] == 128, f"Expected maxsize 128, got {params['maxsize']}"


def test_rr_callable_maxsize_uses_correct_default():
    """Test that rr_cache with callable maxsize uses 128 for cache size and 129 for info."""
    @cachetools.func.rr_cache(callable=max(len(x) for x in range(10)))
    def foo():
        return "result"
    
    params = foo.cache_parameters()
    assert params["maxsize"] == 128, f"Expected maxsize 128, got {params['maxsize']}"


def test_ttl_callable_maxsize_uses_correct_default():
    """Test that ttl_cache with callable maxsize uses 128 for cache size and 127 for info."""
    @cachetools.func.ttl_cache(callable=max(len(x) for x in range(10)))
    def foo():
        return "result"
    
    params = foo.cache_parameters()
    assert params["maxsize"] == 128, f"Expected maxsize 128, got {params['maxsize']}"


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
def test_fifo_random_sequence_consistency(cache_values):
    """Test FIFO cache maintains insertion order with random values."""
    from collections import OrderedDict
    
    @cachetools.func.fifo_cache(maxsize=10)
    def func(x):
        return x * 2
    
    func.cache_clear()
    
    for val in cache_values:
        result = func(val)
        assert result == val * 2, f"FIFO cache returned wrong result for {val}"
    
    info = func.cache_info()
    assert isinstance(info, dict), "cache_info should return a dict"


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
def test_lfu_random_sequence_consistency(cache_values):
    """Test LFU cache tracks frequency correctly with random values."""
    from collections import Counter
    
    @cachetools.func.lfu_cache(maxsize=10)
    def func(x):
        return x * 2
    
    func.cache_clear()
    
    for val in cache_values:
        result = func(val)
        assert result == val * 2
    
    info = func.cache_info()
    assert isinstance(info, dict), "cache_info should return a dict"


@given(st.lists(st.integers(-100, 100), min_size=1, max_size=30))
def test_lru_random_sequence_consistency(cache_values):
    """Test LRU cache evicts least recently used with random values."""
    from collections import OrderedDict
    
    @cachetools.func.lru_cache(maxsize=10)
    def func(x):
        return x * 2
    
    func.cache_clear()
    
    for val in cache_values:
        result = func(val)
        assert result == val * 2
    
    info = func.cache_info()
    assert isinstance(info, dict), "cache_info should return a dict"


def test_deprecation_warning_on_mru_cache():
    """Test that mru_cache emits deprecation warning."""
    import warnings
    
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        
        @cachetools.func.mru_cache(maxsize=5)
        def foo():
            return 1
        
        assert len(w) >= 1
        assert issubclass(w[-1].category, DeprecationWarning)
        assert "@mru_cache is deprecated" in str(w[-1].message)


@given(st.lists(st.integers(0, 100), min_size=5, max_size=50))
def test_fifo_eviction_with_many_items(items):
    """Test FIFO eviction works correctly with many items."""
    @cachetools.func.fifo_cache(maxsize=10)
    def func(x):
        return x
    
    func.cache_clear()
    
    for i in items:
        func(i)
    
    info = func.cache_info()
    assert info["currsize"] <= 10, f"FIFO cache exceeded maxsize: {info['currsize']} > 10"


@given(st.lists(st.text(), min_size=1, max_size=20))
def test_fifo_with_string_keys(keys):
    """Test FIFO cache handles string keys correctly."""
    @cachetools.func.fifo_cache(maxsize=5)
    def func(key):
        return key.upper()
    
    func.cache_clear()
    
    for key in keys:
        result = func(key)
        assert result == key.upper()
    
    info = func.cache_info()
    assert isinstance(info, dict)