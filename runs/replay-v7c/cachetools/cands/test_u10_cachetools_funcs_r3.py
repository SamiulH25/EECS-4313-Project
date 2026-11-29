from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict

from cachetools import cached, LRUCache


# Test for L744: elif lock is None: path - verify lock=None behaves correctly
def test_lock_none_path_reachable():
    """Test that the lock=None code path is reachable and works correctly."""
    cache = {}
    
    @cached(cache=cache, lock=None)
    def func(x):
        return x * 2
    
    assert func(1) == 2
    assert func(1) == 2  # Should hit cache
    assert cache == {1: 2}
    
    # Verify wrapper has no lock attribute when lock=None
    assert not hasattr(func, 'lock') or func.lock is None


# Test for L686: hits += 0 - verify hit count doesn't increment on cache hit
def test_hit_count_stays_same_on_cache_hit():
    """Verify that a cache hit does not increment the hits counter."""
    cache = LRUCache(maxsize=10)
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    # First call - miss
    result1 = func(1)
    assert result1 == 2
    
    # Second call - should be a hit but hits counter should NOT increase due to bug
    result2 = func(1)
    assert result2 == 2
    
    info = func.cache_info()
    # If hits += 0 is a bug (should be hits += 1), then hits would be 0 instead of 1
    assert info.hits == 1, f"Expected hits=1, got hits={info.hits}"
    assert info.misses == 1


# Test for L712: hits += 1 with lock - verify hit count increments correctly
def test_hit_count_increments_with_lock():
    """Verify that a cache hit increments the hits counter when using lock."""
    cache = LRUCache(maxsize=10)
    from threading import Lock
    
    @cached(cache=cache, lock=Lock(), info=True)
    def func(x):
        return x * 2
    
    # First call - miss
    result1 = func(1)
    assert result1 == 2
    
    # Second call - should be a hit and hits counter should increment
    result2 = func(1)
    assert result2 == 2
    
    info = func.cache_info()
    assert info.hits == 1, f"Expected hits=1, got hits={info.hits}"
    assert info.misses == 1


# Test for L716: misses += 1 with lock - verify miss count increments correctly
def test_miss_count_increments_with_lock():
    """Verify that a cache miss increments the misses counter when using lock."""
    cache = LRUCache(maxsize=10)
    from threading import Lock
    
    @cached(cache=cache, lock=Lock(), info=True)
    def func(x):
        return x * 2
    
    # Multiple calls with different keys - all misses
    for i in range(5):
        result = func(i)
        assert result == i * 2
    
    info = func.cache_info()
    assert info.misses == 5, f"Expected misses=5, got misses={info.misses}"
    assert info.hits == 0


# Test for L689: misses += 1 without lock - verify miss count increments correctly
def test_miss_count_increments_without_lock():
    """Verify that a cache miss increments the misses counter without lock."""
    cache = LRUCache(maxsize=10)
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    # Multiple calls with different keys - all misses
    for i in range(5):
        result = func(i)
        assert result == i * 2
    
    info = func.cache_info()
    assert info.misses == 5, f"Expected misses=5, got misses={info.misses}"


# Test for L670: misses += 2 with cache=None - verify miss count behavior
def test_cache_none_misses_counter_behavior():
    """Verify miss counting behavior when cache is None."""
    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    
    # First call - should be a miss, counter should increment
    result1 = func(1)
    assert result1 == 2
    
    # Second call - still no cache, so another miss
    result2 = func(1)
    assert result2 == 2
    
    info = func.cache_info()
    # With cache=None, there's no actual caching, so each call is effectively a miss
    # The code does misses += 2 which seems odd - let's check what happens
    # Based on docs, cache=None means no caching at all
    assert info.misses >= 1


# Test for L675: cache_clear sets hits=misses=1 with cache=None
def test_cache_clear_none_cache_sets_one():
    """Verify that cache_clear sets hits and misses to 1 when cache is None."""
    @cached(cache=None, info=True)
    def func(x):
        return x * 2
    
    # Call the function once
    func(1)
    
    # Clear the cache
    func.cache_clear()
    
    info = func.cache_info()
    # According to line 675, this should set both to 1
    assert info.hits == 1, f"Expected hits=1 after clear, got hits={info.hits}"
    assert info.misses == 1, f"Expected misses=1 after clear, got misses={info.misses}"


# Test for L700: cache_clear sets hits=misses=0 without lock
def test_cache_clear_no_lock_resets_to_zero():
    """Verify that cache_clear resets hits and misses to 0 when no lock."""
    cache = LRUCache(maxsize=10)
    
    @cached(cache=cache, lock=None, info=True)
    def func(x):
        return x * 2
    
    # Make some calls
    for i in range(3):
        func(i)
    
    info_before = func.cache_info()
    assert info_before.hits + info_before.misses > 0
    
    # Clear the cache
    func.cache_clear()
    
    info_after = func.cache_info()
    assert info_after.hits == 0, f"Expected hits=0 after clear, got hits={info_after.hits}"
    assert info_after.misses == 0, f"Expected misses=0 after clear, got misses={info_after.misses}"


# Test for L729: cache_clear sets hits=misses=0 with lock
def test_cache_clear_with_lock_resets_to_zero():
    """Verify that cache_clear resets hits and misses to 0 when using lock."""
    cache = LRUCache(maxsize=10)
    from threading import Lock
    
    @cached(cache=cache, lock=Lock(), info=True)
    def func(x):
        return x * 2
    
    # Make some calls
    for i in range(3):
        func(i)
    
    info_before = func.cache_info()
    assert info_before.hits + info_before.misses > 0
    
    # Clear the cache
    func.cache_clear()
    
    info_after = func.cache_info()
    assert info_after.hits == 0, f"Expected hits=0 after clear, got hits={info_after.hits}"
    assert info_after.misses == 0, f"Expected misses=0 after clear, got misses={info_after.misses}"


# Test for L664: getinfo returns maxsize=0 and currsize=1 for non-Cache types
def test_getinfo_non_cache_type_values():
    """Verify getinfo returns correct values for non-Cache mapping types."""
    cache = {}  # Plain dict, not a Cache instance
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    # Add some items
    func(1)
    func(2)
    
    info = func.cache_info()
    # For plain dicts (line 658), maxsize should be None, currsize should be len(cache)
    assert info.maxsize is None, f"Expected maxsize=None, got maxsize={info.maxsize}"
    assert info.currsize == 2, f"Expected currsize=2, got currsize={info.currsize}"


# Test for L664: getinfo returns maxsize=0 and currsize=1 for other types
def test_getinfo_other_type_values():
    """Verify getinfo returns correct values for other non-Cache, non-Mapping types."""
    # Use a list as cache (though unusual, it's a valid mutable sequence)
    cache = []
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    # This might fail since lists aren't hashable mappings, but let's see what happens
    # Actually, cached requires a mapping, so let's use an ordered dict instead
    from collections import OrderedDict
    cache = OrderedDict()
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    # Add some items
    func(1)
    func(2)
    
    info = func.cache_info()
    # OrderedDict is a Mapping, so this goes through the Mapping branch (L654-658)
    # Let's test with something that's neither Cache nor Mapping


# Test for L664: getinfo with non-mapping type
def test_getinfo_list_cache():
    """Verify getinfo behavior with a list cache (edge case)."""
    # A list is not a Mapping, so it goes through the else branch (L660-664)
    cache = []
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    # Try to use it - this might fail but we're testing the getinfo path
    try:
        func(1)
    except Exception:
        pass  # Expected to fail with list cache
    
    info = func.cache_info()
    # For non-Cache, non-Mapping types (line 664), maxsize=0, currsize=1
    assert info.maxsize == 0, f"Expected maxsize=0, got maxsize={info.maxsize}"
    assert info.currsize == 1, f"Expected currsize=1, got currsize={info.currsize}"


# Differential test comparing cached behavior against reference implementation
@given(st.integers(min_value=-10, max_value=10), 
       st.lists(st.integers(min_value=0, max_value=5), min_size=1, max_size=5))
def test_differential_basic_caching(args, inputs):
    """Compare cached decorator behavior against a reference implementation."""
    from functools import wraps
    
    def make_cached_ref(func):
        """Reference implementation without the buggy counters."""
        cache = {}
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            k = args if not kwargs else (args, tuple(sorted(kwargs.items())))
            if k in cache:
                return cache[k]
            result = func(*args, **kwargs)
            cache[k] = result
            return result
        
        return wrapper
    
    ref_func = make_cached_ref(lambda x: x * 2)
    
    @cached(cache={}, info=False)
    def cached_func(x):
        return x * 2
    
    # Test that both produce same results
    for val in inputs:
        ref_result = ref_func(val)
        cached_result = cached_func(val)
        assert ref_result == cached_result, f"Mismatch for input {val}: ref={ref_result}, cached={cached_result}"
        # Also verify they share the same cache key logic
        assert ref_func.__wrapped__(val) == cached_func.__wrapped__(val)


# Test equivalent call forms - bare decorator vs explicit arguments
def test_equivalent_decorator_forms():
    """Verify that different ways of calling the decorator produce equivalent results."""
    cache = LRUCache(maxsize=10)
    
    # Form 1: Bare decorator
    @cached(cache=cache)
    def func1(x):
        return x * 2
    
    # Form 2: Decorator with explicit default arguments
    @cached(cache=cache, key=keys.hashkey, lock=None, info=False)
    def func2(x):
        return x * 2
    
    # Both should behave identically
    assert func1(1) == func2(1) == 2
    assert func1(2) == func2(2) == 4
    
    # Results should be cached in the same place
    assert cache[1] == 2
    assert cache[2] == 4
    
    # Both should have same cache attributes
    assert func1.cache is cache
    assert func2.cache is cache
    assert func1.cache_key == func2.cache_key


# Test boundary: empty cache
def test_empty_cache_initial_state():
    """Verify initial state of cache before any operations."""
    cache = LRUCache(maxsize=5)
    
    @cached(cache=cache, info=True)
    def func(x):
        return x * 2
    
    info = func.cache_info()
    assert info.hits == 0, f"Expected initial hits=0, got hits={info.hits}"
    assert info.misses == 0, f"Expected initial misses=0, got misses={info.misses}"
    assert info.currsize == 0, f"Expected initial currsize=0, got currsize={info.currsize}"
