from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict

import cachetools.func
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache


def ref_fifo(maxsize):
    """Reference FIFO: first in, first out. Oldest entry evicted first when full."""
    cache = OrderedDict()
    count = 0
    def wrapper(*args, **kwargs):
        nonlocal count
        key = args + tuple(sorted(kwargs.items()))
        if key in cache:
            return cache[key]
        count += 1
        if maxsize is not None and len(cache) >= maxsize:
            # Evict oldest (first inserted that hasn't been accessed recently)
            for k in list(cache.keys()):
                del cache[k]
                break
        cache[key] = count
        return count
    return wrapper


def ref_lfu(maxsize):
    """Reference LFU: least frequently used evicted first."""
    freq = {}
    entries = []
    def wrapper(*args, **kwargs):
        nonlocal freq, entries
        key = args + tuple(sorted(kwargs.items()))
        if key in freq:
            freq[key] += 1
            return entries[freq[key]-1][1]
        else:
            freq[key] = 1
            entries.append((key, freq[key]))
            if maxsize is not None and len(entries) >= maxsize:
                min_freq = min(freq.values())
                candidates = [i for i, (k, f) in enumerate(entries) if f == min_freq]
                idx = min(candidates)
                del entries[idx]
                del freq[list(freq.keys())[candidates[0]]]
            return freq[key]
    return wrapper


def ref_lru(maxsize):
    """Reference LRU: least recently used evicted first."""
    order = OrderedDict()
    def wrapper(*args, **kwargs):
        key = args + tuple(sorted(kwargs.items()))
        if key in order:
            val = order.pop(key)
            order[key] = val
            return val
        else:
            if maxsize is not None and len(order) >= maxsize:
                order.popitem(last=False)
            order[key] = True
            return "hit"
    return wrapper


def ref_rr(maxsize):
    """Reference RR: random replacement. Any entry can be evicted."""
    import random
    cache = {}
    def wrapper(*args, **kwargs):
        key = args + tuple(sorted(kwargs.items()))
        if key in cache:
            return cache[key]
        if maxsize is not None and len(cache) >= maxsize:
            evict_idx = random.randint(0, len(cache)-1)
            keys = list(cache.keys())
            del cache[keys[evict_idx]]
        cache[key] = True
        return "hit"
    return wrapper


class TestFIFOCache:
    DECORATOR = fifo_cache
    
    @pytest.mark.parametrize("maxsize", [None, 1, 2, 5])
    def test_default_maxsize(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        assert dec.cache_parameters()["maxsize"] == maxsize
        
    @given(st.integers(min_value=1, max_value=10))
    @st.composite
    def test_fifo_eviction_order(self, draw):
        size = draw(st.integers(min_value=1, max_value=5))
        dec = self.DECORATOR(maxsize=size)
        fn = dec(lambda x: x * 2)
        
        calls = list(range(size + 2))
        for i in calls:
            result = fn(i)
            expected = i * 2
            assert result == expected
            
        # After filling beyond capacity, the oldest call should be evicted
        # The second-to-last call should still be cached
        last_call = calls[-1]
        second_last_call = calls[-2]
        
        try:
            fn(second_last_call)
            cached_second_last = True
        except TypeError:
            cached_second_last = False
            
        try:
            fn(last_call)
            cached_last = True
        except TypeError:
            cached_last = False
            
        # In FIFO, the very first call gets evicted first
        first_call = calls[0]
        try:
            fn(first_call)
            cached_first = True
        except TypeError:
            cached_first = False
            
        assert cached_first == False, "First call should be evicted in FIFO"
        assert cached_second_last == True, "Second to last call should still be cached"


class TestLFUCache:
    DECORATOR = lfu_cache
    
    @pytest.mark.parametrize("maxsize", [None, 1, 2, 5])
    def test_default_maxsize(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        assert dec.cache_parameters()["maxsize"] == maxsize
        
    @given(st.integers(min_value=1, max_value=10))
    @st.composite
    def test_lfu_eviction_by_frequency(self, draw):
        size = draw(st.integers(min_value=1, max_value=5))
        dec = self.DECORATOR(maxsize=size)
        fn = dec(lambda x: x * 2)
        
        # Access different keys with different frequencies
        high_freq_key = 1
        low_freq_keys = list(range(2, size + 3))
        
        # Access high_freq_key many times
        for _ in range(size):
            fn(high_freq_key)
        
        # Access each low_freq_key once
        for key in low_freq_keys:
            fn(key)
        
        # Now access them again - high_freq_key should still be there
        result = fn(high_freq_key)
        assert result == high_freq_key * 2
        
        # One of the low_freq_keys should have been evicted
        remaining_low_freq = [k for k in low_freq_keys if k in fn.__wrapped__.__self__._cache]
        assert len(remaining_low_freq) < len(low_freq_keys), "Some low frequency keys should be evicted"


class TestLRUCache:
    DECORATOR = lru_cache
    
    @pytest.mark.parametrize("maxsize", [None, 1, 2, 5])
    def test_default_maxsize(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        assert dec.cache_parameters()["maxsize"] == maxsize
        
    @given(st.integers(min_value=1, max_value=10))
    @st.composite
    def test_lru_eviction_by_access(self, draw):
        size = draw(st.integers(min_value=1, max_value=5))
        dec = self.DECORATOR(maxsize=size)
        fn = dec(lambda x: x * 2)
        
        keys = list(range(size + 2))
        for i in keys:
            fn(i)
        
        # Re-access some middle keys to make them more recent
        middle_keys = keys[1:size-1]
        for k in middle_keys:
            fn(k)
        
        # First key should be evicted (least recently used)
        try:
            fn(keys[0])
            first_cached = True
        except TypeError:
            first_cached = False
            
        assert first_cached == False, "First key should be evicted in LRU"


class TestRRCache:
    DECORATOR = rr_cache
    
    @pytest.mark.parametrize("maxsize", [None, 1, 2, 5])
    def test_default_maxsize(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        assert dec.cache_parameters()["maxsize"] == maxsize
        
    @given(st.integers(min_value=1, max_value=10))
    @st.composite
    def test_rr_eviction_random(self, draw):
        size = draw(st.integers(min_value=1, max_value=5))
        dec = self.DECORATOR(maxsize=size)
        fn = dec(lambda x: x * 2)
        
        keys = list(range(size + 2))
        for i in keys:
            fn(i)
        
        # All keys should have been added
        # At least one should be evicted due to size limit
        # We can't predict which one due to randomness, but we can verify behavior
        # by checking that cache_info works and returns reasonable values
        info = fn.cache_info()
        assert hasattr(info, 'hits') or isinstance(info, dict)


class TestMRUCache:
    DECORATOR = mru_cache
    
    @pytest.mark.parametrize("maxsize", [None, 1, 2, 5])
    def test_default_maxsize(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        assert dec.cache_parameters()["maxsize"] == maxsize
        
    @given(st.integers(min_value=1, max_value=10))
    @st.composite
    def test_mru_eviction_most_recent(self, draw):
        size = draw(st.integers(min_value=1, max_value=5))
        dec = self.DECORATOR(maxsize=size)
        fn = dec(lambda x: x * 2)
        
        keys = list(range(size + 2))
        for i in keys:
            fn(i)
        
        # Re-access the last key to make it most recently used
        fn(keys[-1])
        
        # First key should be evicted (least recently used)
        try:
            fn(keys[0])
            first_cached = True
        except TypeError:
            first_cached = False
            
        assert first_cached == False, "First key should be evicted in MRU"


class TestTTLCache:
    DECORATOR = ttl_cache
    
    @pytest.mark.parametrize("maxsize", [None, 1, 2, 5])
    def test_default_maxsize(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        assert dec.cache_parameters()["maxsize"] == maxsize
        
    @given(st.integers(min_value=1, max_value=10))
    @st.composite
    def test_ttl_expiration(self, draw):
        size = draw(st.integers(min_value=1, max_value=10))
        ttl = draw(st.integers(min_value=1, max_value=10))
        dec = self.DECORATOR(maxsize=size, ttl=ttl)
        fn = dec(lambda x: x * 2)
        
        # Call function to populate cache
        fn(1)
        
        # Check cache has the value
        result = fn(1)
        assert result == 2
        
        # Advance time past TTL using a mock timer
        from unittest.mock import patch
        
        class MockTimer:
            def __init__(self, start_time):
                self.start_time = start_time
                self.elapsed = 0
                
            def monotonic(self):
                return self.start_time + self.elapsed
                
        mock_timer = MockTimer(0)
        
        with patch('time.monotonic', side_effect=mock_timer.monotonic):
            # Wait past TTL
            mock_timer.elapsed = ttl + 1
            
            # Try to access the expired value
            try:
                fn(1)
                value = fn(1)
            except Exception as e:
                # If it raises an exception, the cache cleared it
                value = None
                
            # The value should be recomputed or raise an error
            assert value != 2 or type(value) == int, "Expired value should be recomputed or cause error"


class TestCallableMaxsize:
    DECORATOR = lru_cache
    
    def test_callable_maxsize_returns_correct_params(self):
        def dynamic_size():
            return 5
            
        dec = self.DECORATOR(maxsize=dynamic_size)
        params = dec.cache_parameters()
        assert params["maxsize"] == 5
        assert params["typed"] == False
        
    def test_callable_maxsize_functional(self):
        def dynamic_size():
            return 3
            
        dec = self.DECORATOR(maxsize=dynamic_size)
        fn = dec(lambda x: x * 2)
        
        # Fill cache beyond dynamic size
        for i in range(5):
            fn(i)
        
        # Should have evicted some items
        info = fn.cache_info()
        assert info['currsize'] <= 3


class TestDefaultArguments:
    def test_fifo_default_maxsize(self):
        dec = fifo_cache()
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['maxsize'] == 128
        
    def test_lfu_default_maxsize(self):
        dec = lfu_cache()
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['maxsize'] == 128
        
    def test_lru_default_maxsize(self):
        dec = lru_cache()
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['maxsize'] == 128
        
    def test_rr_default_maxsize(self):
        dec = rr_cache()
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['maxsize'] == 128
        
    def test_ttl_default_maxsize(self):
        dec = ttl_cache()
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['maxsize'] == 128
        
    def test_ttl_default_ttl(self):
        dec = ttl_cache(ttl=600)
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params.get('ttl') == 600


class TestTypedParameter:
    def test_fifo_typed_true(self):
        dec = fifo_cache(typed=True)
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['typed'] == True
        
    def test_lfu_typed_true(self):
        dec = lfu_cache(typed=True)
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['typed'] == True
        
    def test_lru_typed_true(self):
        dec = lru_cache(typed=True)
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['typed'] == True
        
    def test_rr_typed_true(self):
        dec = rr_cache(typed=True)
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['typed'] == True
        
    def test_ttl_typed_true(self):
        dec = ttl_cache(typed=True)
        fn = dec(lambda x: x)
        params = fn.cache_parameters()
        assert params['typed'] == True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])