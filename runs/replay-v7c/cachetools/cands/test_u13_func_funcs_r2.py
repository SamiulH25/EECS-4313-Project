from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403
import pytest
import random
from hypothesis import given, strategies as st

import cachetools.func


def test_fifo_callable_maxsize():
    """Test FIFO with callable maxsize - should use 128 as documented."""
    def func(x):
        return x * 2
    
    cache_fn = cachetools.func.fifo_cache(maxsize=lambda: 5)
    decorated = cache_fn(func)
    
    assert decorated.cache_parameters()["maxsize"] == 128
    assert decorated.cache_parameters()["typed"] == False
    
    result1 = decorated(1)
    result2 = decorated(2)
    assert result1 == 2
    assert result2 == 4


def test_lfu_callable_maxsize():
    """Test LFU with callable maxsize - should use 128 as documented."""
    def func(x):
        return x * 2
    
    cache_fn = cachetools.func.lfu_cache(maxsize=lambda: 5)
    decorated = cache_fn(func)
    
    assert decorated.cache_parameters()["maxsize"] == 128
    assert decorated.cache_parameters()["typed"] == False
    
    result1 = decorated(1)
    result2 = decorated(2)
    assert result1 == 2
    assert result2 == 4


def test_lru_callable_maxsize():
    """Test LRU with callable maxsize - should use 128 as documented."""
    def func(x):
        return x * 2
    
    cache_fn = cachetools.func.lru_cache(maxsize=lambda: 5)
    decorated = cache_fn(func)
    
    assert decorated.cache_parameters()["maxsize"] == 128
    assert decorated.cache_parameters()["typed"] == False
    
    result1 = decorated(1)
    result2 = decorated(2)
    assert result1 == 2
    assert result2 == 4


def test_mru_callable_maxsize():
    """Test MRU with callable maxsize - should use 128 as documented."""
    def func(x):
        return x * 2
    
    cache_fn = cachetools.func.mru_cache(maxsize=lambda: 5)
    decorated = cache_fn(func)
    
    assert decorated.cache_parameters()["maxsize"] == 128
    assert decorated.cache_parameters()["typed"] == False
    
    result1 = decorated(1)
    result2 = decorated(2)
    assert result1 == 2
    assert result2 == 4


def test_rr_callable_maxsize():
    """Test RR with callable maxsize - should use 128 as documented."""
    def func(x):
        return x * 2
    
    cache_fn = cachetools.func.rr_cache(maxsize=lambda: 5)
    decorated = cache_fn(func)
    
    assert decorated.cache_parameters()["maxsize"] == 128
    assert decorated.cache_parameters()["typed"] == False
    
    result1 = decorated(1)
    result2 = decorated(2)
    assert result1 == 2
    assert result2 == 4


def test_ttl_callable_maxsize():
    """Test TTL with callable maxsize - should use 128 as documented."""
    def func(x):
        return x * 2
    
    cache_fn = cachetools.func.ttl_cache(maxsize=lambda: 5)
    decorated = cache_fn(func)
    
    assert decorated.cache_parameters()["maxsize"] == 128
    assert decorated.cache_parameters()["typed"] == False
    
    result1 = decorated(1)
    result2 = decorated(2)
    assert result1 == 2
    assert result2 == 4


@given(st.integers(min_value=0, max_value=10), st.booleans())
def test_all_decorators_with_none_maxsize_and_typed(n, typed_flag):
    """Test all decorators work correctly when maxsize is None and typed is set."""
    def func(x):
        return x * 2 + n
    
    for decorator_name in ['fifo', 'lfu', 'lru', 'mru', 'rr', 'ttl']:
        if decorator_name == 'ttl':
            decorated = getattr(cachetools.func, decorator_name)(maxsize=None, typed=typed_flag)
        else:
            decorated = getattr(cachetools.func, decorator_name)(maxsize=None, typed=typed_flag)
        
        result = decorated(n)
        expected = n * 2 + n
        assert result == expected
        
        # Verify cache_parameters returns correct values
        params = decorated.cache_parameters()
        assert params["maxsize"] is None
        assert params["typed"] == typed_flag


def test_fifo_explicit_small_maxsize():
    """Test FIFO cache eviction works correctly with small size."""
    def func(x):
        return f"call_{x}"
    
    @cachetools.func.fifo_cache(maxsize=3)
    def cached_func(x):
        return func(x)
    
    # Fill cache
    r1 = cached_func(1)
    r2 = cached_func(2)
    r3 = cached_func(3)
    assert len(cached_func.cache_info()["cache"]) == 3
    
    # Add one more - oldest (1) should be evicted
    r4 = cached_func(4)
    assert len(cached_func.cache_info()["cache"]) == 3
    assert cached_func.cache_info()["hits"] == 0
    assert cached_func.cache_info()["misses"] == 4
    
    # Check that 1 is gone but others are still there
    try:
        cached_func(1)
        assert False, "Key 1 should have been evicted"
    except KeyError:
        pass  # Expected
    
    # 2, 3, 4 should still work
    assert cached_func(2) == "call_2"
    assert cached_func(3) == "call_3"
    assert cached_func(4) == "call_4"


def test_lfu_explicit_small_maxsize():
    """Test LFU cache eviction works correctly with small size."""
    def func(x):
        return f"call_{x}"
    
    @cachetools.func.lfu_cache(maxsize=3)
    def cached_func(x):
        return func(x)
    
    # Access some items to set their frequency
    cached_func(1)
    cached_func(1)  # freq=2
    cached_func(2)
    cached_func(3)
    cached_func(4)
    
    # Item 1 has highest frequency (2), should not be evicted first
    # Items 2, 3, 4 have freq 1, one of them should be evicted
    info = cached_func.cache_info()
    assert len(info["cache"]) == 3
    
    # The item with lowest frequency among 2,3,4 should be evicted
    # Since they were accessed once each, any could be evicted depending on tie-breaking


def test_lru_explicit_small_maxsize():
    """Test LRU cache eviction works correctly with small size."""
    def func(x):
        return f"call_{x}"
    
    @cachetools.func.lru_cache(maxsize=3)
    def cached_func(x):
        return func(x)
    
    # Fill cache
    cached_func(1)
    cached_func(2)
    cached_func(3)
    assert len(cached_func.cache_info()["cache"]) == 3
    
    # Add one more - oldest (1) should be evicted
    cached_func(4)
    assert len(cached_func.cache_info()["cache"]) == 3
    
    # Check that 1 is gone but others are still there
    try:
        cached_func(1)
        assert False, "Key 1 should have been evicted"
    except KeyError:
        pass  # Expected
    
    # 2, 3, 4 should still work
    assert cached_func(2) == "call_2"
    assert cached_func(3) == "call_3"
    assert cached_func(4) == "call_4"


def test_rr_explicit_small_maxsize():
    """Test RR cache eviction works correctly with small size."""
    def func(x):
        return f"call_{x}"
    
    @cachetools.func.rr_cache(maxsize=3)
    def cached_func(x):
        return func(x)
    
    # Fill cache
    cached_func(1)
    cached_func(2)
    cached_func(3)
    assert len(cached_func.cache_info()["cache"]) == 3
    
    # Add one more - one item should be randomly evicted
    cached_func(4)
    assert len(cached_func.cache_info()["cache"]) == 3
    
    # All original keys might still be there (random eviction)
    # But at least one new key (4) must be present
    assert 4 in cached_func.cache_info()["cache"]


def test_ttl_explicit_small_maxsize_and_custom_timer():
    """Test TTL cache expiration works correctly."""
    from time import monotonic
    
    class FakeTimer:
        def __init__(self, start_time):
            self.current = start_time
        
        def __call__(self):
            return self.current
    
    fake_timer = FakeTimer(1000)
    
    call_count = [0]
    
    @cachetools.func.ttl_cache(maxsize=3, ttl=50, timer=fake_timer)
    def cached_func(x):
        call_count[0] += 1
        return f"call_{x}"
    
    # Fill cache
    cached_func(1)
    cached_func(2)
    cached_func(3)
    assert len(cached_func.cache_info()["cache"]) == 3
    
    # Advance time past TTL
    fake_timer.current = 1050
    
    # Keys should be expired
    try:
        cached_func(1)
        assert False, "Key 1 should have expired"
    except KeyError:
        pass
    
    try:
        cached_func(2)
        assert False, "Key 2 should have expired"
    except KeyError:
        pass
    
    try:
        cached_func(3)
        assert False, "Key 3 should have expired"
    except KeyError:
        pass
    
    # New calls should work
    assert cached_func(1) == "call_1"
    assert call_count[0] == 4  # One hit, three misses


def test_equivalent_default_vs_explicit_defaults():
    """Test that omitting defaults behaves same as passing them explicitly."""
    def func(x):
        return x * 2
    
    # Default calls
    d1_fifo = cachetools.func.fifo_cache()(func)
    d1_lfu = cachetools.func.lfu_cache()(func)
    d1_lru = cachetools.func.lru_cache()(func)
    d1_mru = cachetools.func.mru_cache()(func)
    d1_rr = cachetools.func.rr_cache()(func)
    d1_ttl = cachetools.func.ttl_cache()(func)
    
    # Explicit default calls
    e1_fifo = cachetools.func.fifo_cache(maxsize=128, typed=False)(func)
    e1_lfu = cachetools.func.lfu_cache(maxsize=128, typed=False)(func)
    e1_lru = cachetools.func.lru_cache(maxsize=128, typed=False)(func)
    e1_mru = cachetools.func.mru_cache(maxsize=128, typed=False)(func)
    e1_rr = cachetools.func.rr_cache(maxsize=128, typed=False)(func)
    e1_ttl = cachetools.func.ttl_cache(maxsize=128, ttl=600, timer=cachetools.time.monotonic, typed=False)(func)
    
    # Both sets should produce identical results
    for i in range(5):
        for name, d, e in [
            ('fifo', d1_fifo, e1_fifo),
            ('lfu', d1_lfu, e1_lfu),
            ('lru', d1_lru, e1_lru),
            ('mru', d1_mru, e1_mru),
            ('rr', d1_rr, e1_rr),
            ('ttl', d1_ttl, e1_ttl),
        ]:
            assert d(i) == e(i), f"{name}({i}) differs between default and explicit"
            assert d.cache_parameters() == e.cache_parameters(), f"{name} parameters differ"


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_fifo_differential_model_consistency(data_list):
    """Compare FIFO against a reference implementation."""
    data = list(data_list)
    
    # Reference FIFO implementation
    ref_cache = {}
    ref_order = []
    ref_capacity = 3
    
    def ref_get(key):
        if key in ref_cache:
            ref_order.remove(key)
            ref_order.append(key)
            return ref_cache[key]
        raise KeyError(key)
    
    def ref_put(key, value):
        if key in ref_cache:
            ref_order.remove(key)
        elif len(ref_order) >= ref_capacity:
            evict_key = ref_order.pop(0)
            del ref_cache[evict_key]
        ref_cache[key] = value
        ref_order.append(key)
    
    # Our FIFO cache
    @cachetools.func.fifo_cache(maxsize=ref_capacity)
    def cached_func(x):
        return x * 2
    
    # Run through the data
    for x in data:
        try:
            val = cached_func(x)
            ref_get(x)
            ref_put(x, val)
        except KeyError:
            ref_get(x)
            ref_put(x, val)
    
    # Compare states
    our_keys = set(cached_func.cache_info()["cache"].keys())
    ref_keys = set(ref_cache.keys())
    
    assert our_keys == ref_keys, f"FIFO keys mismatch: ours={our_keys}, ref={ref_keys}"
    
    # Verify values match for common keys
    for k in our_keys & ref_keys:
        assert cached_func(k) == ref_get(k), f"FIFO value mismatch for key {k}"


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_lfu_differential_model_consistency(data_list):
    """Compare LFU against a reference implementation."""
    data = list(data_list)
    
    # Reference LFU implementation
    ref_cache = {}
    ref_freq = {}
    ref_capacity = 3
    
    def ref_get(key):
        if key in ref_cache:
            ref_freq[key] += 1
            return ref_cache[key]
        raise KeyError(key)
    
    def ref_put(key, value):
        if key in ref_cache:
            ref_freq[key] += 1
        elif len(ref_cache) >= ref_capacity:
            # Evict least frequent
            min_freq = min(ref_freq.values())
            candidates = [k for k, v in ref_freq.items() if v == min_freq]
            evict_key = random.choice(candidates)
            del ref_cache[evict_key]
            del ref_freq[evict_key]
        ref_cache[key] = value
        ref_freq[key] = 1
    
    # Our LFU cache
    @cachetools.func.lfu_cache(maxsize=ref_capacity)
    def cached_func(x):
        return x * 2
    
    # Run through the data
    for x in data:
        try:
            val = cached_func(x)
            ref_get(x)
            ref_put(x, val)
        except KeyError:
            ref_get(x)
            ref_put(x, val)
    
    # Compare states
    our_keys = set(cached_func.cache_info()["cache"].keys())
    ref_keys = set(ref_cache.keys())
    
    assert our_keys == ref_keys, f"LFU keys mismatch: ours={our_keys}, ref={ref_keys}"
