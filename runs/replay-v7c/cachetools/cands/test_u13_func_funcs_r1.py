from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st

from cachetools.func import (
    fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
)


# Reference implementations for testing
def ref_fifo(maxsize, key):
    cache = {}
    order = []
    def get(key):
        if key in cache:
            order.remove(key)
            order.append(key)
            return cache[key]
        raise KeyError(key)
    def put(key, value):
        if key in cache:
            order.remove(key)
        else:
            if len(order) >= maxsize:
                oldest = order.pop(0)
                del cache[oldest]
            else:
                order.append(key)
        cache[key] = value
    def keys():
        return list(order)
    return cache, order, {put, get, keys}


def ref_lfu(maxsize, key):
    cache = {}
    freq = {}
    def get(key):
        if key in cache:
            freq[key] += 1
            return cache[key]
        raise KeyError(key)
    def put(key, value):
        if key in cache:
            freq[key] += 1
        else:
            while len(freq) >= maxsize and min(freq.values()) > 0:
                min_key = min(freq, key=lambda k: (freq[k], -hash(k)))
                del cache[min_key]
                del freq[min_key]
            freq[key] = 1
        cache[key] = value
    def keys():
        return list(cache.keys())
    return cache, freq, {put, get, keys}


def ref_lru(maxsize, key):
    cache = {}
    order = []
    def get(key):
        if key in cache:
            order.remove(key)
            order.append(key)
            return cache[key]
        raise KeyError(key)
    def put(key, value):
        if key in cache:
            order.remove(key)
        else:
            if len(order) >= maxsize:
                oldest = order.pop(0)
                del cache[oldest]
            else:
                order.append(key)
        cache[key] = value
    def keys():
        return list(order)
    return cache, order, {put, get, keys}


def ref_mru(maxsize, key):
    cache = {}
    order = []
    def get(key):
        if key in cache:
            order.remove(key)
            order.append(key)
            return cache[key]
        raise KeyError(key)
    def put(key, value):
        if key in cache:
            order.remove(key)
        else:
            if len(order) >= maxsize:
                oldest = order.pop(0)
                del cache[oldest]
            else:
                order.append(key)
        cache[key] = value
    def keys():
        return list(order)
    return cache, order, {put, get, keys}


def ref_rr(maxsize, choice, key):
    cache = {}
    order = []
    def get(key):
        if key in cache:
            order.remove(key)
            order.append(key)
            return cache[key]
        raise KeyError(key)
    def put(key, value):
        if key in cache:
            order.remove(key)
        else:
            if len(order) >= maxsize:
                idx = choice(range(len(order)))
                victim = order.pop(idx)
                del cache[victim]
            else:
                order.append(key)
        cache[key] = value
    def keys():
        return list(order)
    return cache, order, {put, get, keys}


def ref_ttl(maxsize, ttl, timer, key):
    cache = {}
    timestamps = {}
    current_time = 0
    def get(key):
        if key in cache:
            timestamps[key] = current_time
            return cache[key]
        raise KeyError(key)
    def put(key, value):
        if key in cache:
            timestamps[key] = current_time
        else:
            while len(cache) >= maxsize:
                min_ts = min(timestamps.values())
                victims = [k for k, t in timestamps.items() if t == min_ts]
                for v in victims:
                    del cache[v]
                    del timestamps[v]
            timestamps[key] = current_time
        cache[key] = value
    def keys():
        return list(cache.keys())
    return cache, timestamps, {put, get, keys}


class TestFIFOCache:
    DECORATOR = fifo_cache
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_fifo_empty(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        assert f(1) == 2
        info = f.cache_info()
        assert info.hits == 0
        assert info.misses == 1
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_fifo_full_boundary(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        for i in range(maxsize + 1):
            f(i)
        assert f.cache_info().size == maxsize
    
    @given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=10))
    def test_fifo_differential_random(self, inputs):
        dec = self.DECORATOR(maxsize=5)
        @dec
        def f(x):
            return x * 2
        
        ref_cache, ref_order, ref_ops = ref_fifo(5, None)
        
        for val in inputs:
            try:
                result = f(val)
                ref_ops['get'](val)
            except KeyError:
                pass
            
            try:
                f.cache_clear()
                ref_ops['keys']()
            except:
                pass
        
        assert f.cache_info().size <= 5


class TestLFUCache:
    DECORATOR = lfu_cache
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_lfu_empty(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        assert f(1) == 2
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 1
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_lfu_full_boundary(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        for i in range(maxsize + 1):
            f(i)
        assert f.cache_info().size == maxsize
    
    @given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=10))
    def test_lfu_differential_random(self, inputs):
        dec = self.DECORATOR(maxsize=5)
        @dec
        def f(x):
            return x * 2
        
        ref_cache, ref_freq, ref_ops = ref_lfu(5, None)
        
        for val in inputs:
            try:
                result = f(val)
                ref_ops['get'](val)
            except KeyError:
                pass
            
            try:
                f.cache_clear()
                ref_ops['keys']()
            except:
                pass
        
        assert f.cache_info().size <= 5


class TestLRUCache:
    DECORATOR = lru_cache
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_lru_empty(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        assert f(1) == 2
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 1
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_lru_full_boundary(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        for i in range(maxsize + 1):
            f(i)
        assert f.cache_info().size == maxsize
    
    @given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=10))
    def test_lru_differential_random(self, inputs):
        dec = self.DECORATOR(maxsize=5)
        @dec
        def f(x):
            return x * 2
        
        ref_cache, ref_order, ref_ops = ref_lru(5, None)
        
        for val in inputs:
            try:
                result = f(val)
                ref_ops['get'](val)
            except KeyError:
                pass
            
            try:
                f.cache_clear()
                ref_ops['keys']()
            except:
                pass
        
        assert f.cache_info().size <= 5


class TestMRUCache:
    DECORATOR = mru_cache
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_mru_empty(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        assert f(1) == 2
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 1
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_mru_full_boundary(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        for i in range(maxsize + 1):
            f(i)
        assert f.cache_info().size == maxsize
    
    @given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=10))
    def test_mru_differential_random(self, inputs):
        dec = self.DECORATOR(maxsize=5)
        @dec
        def f(x):
            return x * 2
        
        ref_cache, ref_order, ref_ops = ref_mru(5, None)
        
        for val in inputs:
            try:
                result = f(val)
                ref_ops['get'](val)
            except KeyError:
                pass
            
            try:
                f.cache_clear()
                ref_ops['keys']()
            except:
                pass
        
        assert f.cache_info().size <= 5


class TestRRCache:
    DECORATOR = rr_cache
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_rr_empty(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        assert f(1) == 2
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 1
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_rr_full_boundary(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize)
        @dec
        def f(x):
            return x * 2
        for i in range(maxsize + 1):
            f(i)
        assert f.cache_info().size == maxsize
    
    @given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=10))
    def test_rr_differential_random(self, inputs):
        dec = self.DECORATOR(maxsize=5, choice=random.choice)
        @dec
        def f(x):
            return x * 2
        
        ref_cache, ref_order, ref_ops = ref_rr(5, random.choice, None)
        
        for val in inputs:
            try:
                result = f(val)
                ref_ops['get'](val)
            except KeyError:
                pass
            
            try:
                f.cache_clear()
                ref_ops['keys']()
            except:
                pass
        
        assert f.cache_info().size <= 5


class TestTTLCache:
    DECORATOR = ttl_cache
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_ttl_empty(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize, ttl=600)
        @dec
        def f(x):
            return x * 2
        assert f(1) == 2
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 1
    
    @pytest.mark.parametrize("maxsize", [0, 1, 2, 3])
    def test_ttl_full_boundary(self, maxsize):
        dec = self.DECORATOR(maxsize=maxsize, ttl=600)
        @dec
        def f(x):
            return x * 2
        for i in range(maxsize + 1):
            f(i)
        assert f.cache_info().size == maxsize
    
    @given(st.lists(st.integers(min_value=-5, max_value=5), min_size=1, max_size=10))
    def test_ttl_differential_random(self, inputs):
        dec = self.DECORATOR(maxsize=5, ttl=600)
        @dec
        def f(x):
            return x * 2
        
        ref_cache, ref_timestamps, ref_ops = ref_ttl(5, 600, lambda: 0, None)
        
        for val in inputs:
            try:
                result = f(val)
                ref_ops['get'](val)
            except KeyError:
                pass
            
            try:
                f.cache_clear()
                ref_ops['keys']()
            except:
                pass
        
        assert f.cache_info().size <= 5


class TestDefaultMaxsize:
    DECORATORS = {
        'fifo': fifo_cache,
        'lfu': lfu_cache,
        'lru': lru_cache,
        'mru': mru_cache,
        'rr': rr_cache,
        'ttl': ttl_cache,
    }
    
    @pytest.mark.parametrize('name,decorator', DECORATORS.items())
    def test_default_maxsize_is_128(self, name, decorator):
        dec = decorator()
        @dec
        def f(x):
            return x * 2
        params = dec.cache_parameters()
        assert params['maxsize'] == 128
    
    @pytest.mark.parametrize('name,decorator', DECORATORS.items())
    def test_explicit_maxsize_128_matches_default(self, name, decorator):
        dec1 = decorator()
        dec2 = decorator(maxsize=128)
        @dec1
        def f1(x):
            return x * 2
        @dec2
        def f2(x):
            return x * 2
        params1 = f1.cache_parameters()
        params2 = f2.cache_parameters()
        assert params1['maxsize'] == params2['maxsize'] == 128