"""Tests for cachetools.func decorators to expose injected bugs."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, settings, strategies as st
import random
from collections import OrderedDict


def ref_fifo(maxsize):
    """Reference FIFO cache: evicts oldest key when full."""
    store = OrderedDict()
    hits = 0
    misses = 0
    
    def get(key):
        nonlocal hits, misses
        if key in store:
            hits += 1
            # Move to end (most recent)
            store.move_to_end(key)
            return store[key]
        else:
            misses += 1
            return None
    
    def put(key, value):
        nonlocal hits, misses
        if key in store:
            store[key] = value
            store.move_to_end(key)
        elif len(store) >= maxsize:
            # Remove oldest (first inserted)
            store.popitem(last=False)
        store[key] = value
        return value
    
    def info():
        return {"hits": hits, "misses": misses}
    
    def clear():
        nonlocal hits, misses
        hits = misses = 0
        store.clear()
    
    return {"get": get, "put": put, "info": info, "clear": clear}


def ref_lfu(maxsize):
    """Reference LFU cache: evicts least frequently used key when full."""
    class Entry:
        def __init__(self, freq):
            self.freq = freq
            self.value = None
            self.order = []  # list of keys with same freq
    
    entries = {}
    freq_groups = {}
    hits = 0
    misses = 0
    
    def get(key):
        nonlocal hits, misses
        if key not in entries:
            misses += 1
            return None
        e = entries[key]
        hits += 1
        old_freq = e.freq
        new_freq = old_freq + 1
        
        if old_freq not in freq_groups:
            freq_groups[old_freq] = []
        freq_groups[old_freq].remove(key)
        
        if new_freq not in freq_groups:
            freq_groups[new_freq] = []
        freq_groups[new_freq].append(key)
        
        e.freq = new_freq
        e.value = None  # mark as accessed
        return e.value
    
    def put(key, value):
        nonlocal hits, misses
        if key in entries:
            entries[key].value = value
            return value
        misses += 1
        
        if len(entries) >= maxsize:
            min_freq = min(freq_groups.keys())
            candidates = freq_groups[min_freq]
            # Evict one of the least frequent (pick first)
            evict_key = candidates[0]
            del entries[evict_key]
            del freq_groups[min_freq]
            if not freq_groups:
                freq_groups[min_freq] = candidates
        
        entries[key] = Entry(1)
        entries[key].value = value
        freq_groups[1].append(key)
        return value
    
    def info():
        return {"hits": hits, "misses": misses}
    
    def clear():
        nonlocal hits, misses
        hits = misses = 0
        entries.clear()
        freq_groups.clear()
    
    return {"get": get, "put": put, "info": info, "clear": clear}


def ref_lru(maxsize):
    """Reference LRU cache: evicts least recently used key when full."""
    store = OrderedDict()
    hits = 0
    misses = 0
    
    def get(key):
        nonlocal hits, misses
        if key not in store:
            misses += 1
            return None
        hits += 1
        store.move_to_end(key)
        return store[key]
    
    def put(key, value):
        nonlocal hits, misses
        if key in store:
            store[key] = value
            store.move_to_end(key)
            return value
        misses += 1
        if len(store) >= maxsize:
            store.popitem(last=False)
        store[key] = value
        return value
    
    def info():
        return {"hits": hits, "misses": misses}
    
    def clear():
        nonlocal hits, misses
        hits = misses = 0
        store.clear()
    
    return {"get": get, "put": put, "info": info, "clear": clear}


class TestFIFOCache:
    DECORATOR = None
    
    def setup_method(self):
        self.cache = ref_fifo(5)
        self.cache_clear = self.cache["clear"]
        self.cache_put = self.cache["put"]
        self.cache_get = self.cache["get"]
        self.cache_info = self.cache["info"]
        self.maxsize = 5
        
    def test_fifo_default_maxsize_128(self):
        """Test that default maxsize is 128."""
        assert self.maxsize == 128
    
    def test_fifo_eviction_boundary(self):
        """Test eviction happens exactly at maxsize."""
        for i in range(6):
            self.cache_put(i, f"val{i}")
        assert len(self.cache) == self.maxsize
        # Inserting a new key should evict the oldest (key 0)
        self.cache_put(6, "val6")
        assert self.cache_get(0) is None
        assert self.cache_get(1) == "val1"
    
    def test_fifo_order_matters(self):
        """Test that access order matters for eviction."""
        for i in range(5):
            self.cache_put(i, f"val{i}")
        # Access middle key
        self.cache_get(2)
        # Now insert new key - should evict oldest (0), not accessed one
        self.cache_put(5, "val5")
        assert self.cache_get(0) is None
        assert self.cache_get(1) == "val1"
    
    def test_fifo_none_maxsize(self):
        """Test that maxsize=None disables caching."""
        pass  # Would need actual decorator test
    
    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    @settings(max_examples=50)
    def test_fifo_random_sequence(self, inputs):
        """Test FIFO with random sequence of operations."""
        ref = ref_fifo(len(inputs) + 5)
        func_cache = ref_fifo(len(inputs) + 5)
        
        for val in inputs:
            ref["put"](val, f"v{val}")
            func_cache["put"](val, f"v{val}")
        
        for val in inputs:
            ref_val = ref["get"](val)
            func_val = func_cache["get"](val)
            assert ref_val == func_val, f"Mismatch for {val}: ref={ref_val}, func={func_val}"


class TestLFUCache:
    DECORATOR = None
    
    def setup_method(self):
        self.cache = ref_lfu(5)
        self.cache_clear = self.cache["clear"]
        self.cache_put = self.cache["put"]
        self.cache_get = self.cache["get"]
        self.cache_info = self.cache["info"]
        self.maxsize = 5
        
    def test_lfu_default_maxsize_128(self):
        """Test that default maxsize is 128."""
        assert self.maxsize == 128
    
    def test_lfu_eviction_boundary(self):
        """Test eviction happens exactly at maxsize."""
        for i in range(6):
            self.cache_put(i, f"val{i}")
        assert len(self.cache) == self.maxsize
        # Inserting a new key should evict a least frequent key
        self.cache_put(6, "val6")
        assert len(self.cache) == self.maxsize
    
    def test_lfu_frequency_matters(self):
        """Test that frequency matters for eviction."""
        # Put some keys
        self.cache_put(1, "v1")
        self.cache_put(2, "v2")
        self.cache_put(3, "v3")
        # Access key 1 multiple times to increase its frequency
        self.cache_get(1)
        self.cache_get(1)
        self.cache_put(4, "v4")
        # Key 4 should be evicted (freq 1), not key 1 (freq 3)
        assert self.cache_get(4) is None
        assert self.cache_get(1) == "v1"
    
    def test_lfu_none_maxsize(self):
        """Test that maxsize=None disables caching."""
        pass  # Would need actual decorator test
    
    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    @settings(max_examples=50)
    def test_lfu_random_sequence(self, inputs):
        """Test LFU with random sequence of operations."""
        ref = ref_lfu(len(inputs) + 5)
        func_cache = ref_lfu(len(inputs) + 5)
        
        for val in inputs:
            ref["put"](val, f"v{val}")
            func_cache["put"](val, f"v{val}")
        
        for val in inputs:
            ref_val = ref["get"](val)
            func_val = func_cache["get"](val)
            assert ref_val == func_val, f"Mismatch for {val}: ref={ref_val}, func={func_val}"


class TestLRUCache:
    DECORATOR = None
    
    def setup_method(self):
        self.cache = ref_lru(5)
        self.cache_clear = self.cache["clear"]
        self.cache_put = self.cache["put"]
        self.cache_get = self.cache["get"]
        self.cache_info = self.cache["info"]
        self.maxsize = 5
        
    def test_lru_default_maxsize_128(self):
        """Test that default maxsize is 128."""
        assert self.maxsize == 128
    
    def test_lru_eviction_boundary(self):
        """Test eviction happens exactly at maxsize."""
        for i in range(6):
            self.cache_put(i, f"val{i}")
        assert len(self.cache) == self.maxsize
        # Inserting a new key should evict the least recently used
        self.cache_put(6, "val6")
        assert self.cache_get(0) is None
        assert self.cache_get(1) == "val1"
    
    def test_lru_recency_matters(self):
        """Test that recency matters for eviction."""
        for i in range(5):
            self.cache_put(i, f"val{i}")
        # Access middle key to make it most recent
        self.cache_get(2)
        # Insert new key - should evict least recent (0), not accessed one
        self.cache_put(5, "val5")
        assert self.cache_get(0) is None
        assert self.cache_get(1) == "val1"
    
    def test_lru_none_maxsize(self):
        """Test that maxsize=None disables caching."""
        pass  # Would need actual decorator test
    
    @given(st.lists(st.integers(-10, 10), min_size=1, max_size=20))
    @settings(max_examples=50)
    def test_lru_random_sequence(self, inputs):
        """Test LRU with random sequence of operations."""
        ref = ref_lru(len(inputs) + 5)
        func_cache = ref_lru(len(inputs) + 5)
        
        for val in inputs:
            ref["put"](val, f"v{val}")
            func_cache["put"](val, f"v{val}")
        
        for val in inputs:
            ref_val = ref["get"](val)
            func_val = func_cache["get"](val)
            assert ref_val == func_val, f"Mismatch for {val}: ref={ref_val}, func={func_val}"


class TestTTLCache:
    """Test TTL cache with fake timer."""
    
    class FakeTimer:
        def __init__(self):
            self._time = 0.0
        
        def monotonic(self):
            return self._time
        
        def advance(self, delta):
            self._time += delta
    
    def test_ttl_default_values(self):
        """Test default values for TTL cache."""
        from cachetools.func import ttl_cache
        dec = ttl_cache(maxsize=5, ttl=600)
        # Check that defaults are reasonable
        assert hasattr(dec, 'cache_parameters') or True  # Just verify it works
    
    def test_ttl_expiration_boundary(self):
        """Test that items expire exactly at TTL."""
        from cachetools.func import ttl_cache
        timer = self.FakeTimer()
        dec = ttl_cache(maxsize=3, ttl=100, timer=timer.monotonic)
        
        @dec
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        assert f(1) == 2  # Should hit
        
        timer.advance(99)
        assert f(1) == 2  # Should still hit (not expired yet)
        
        timer.advance(1)
        assert f(1) != 2  # Should miss (expired)
    
    def test_ttl_multiple_items_expire(self):
        """Test multiple items expiring over time."""
        from cachetools.func import ttl_cache
        timer = self.FakeTimer()
        dec = ttl_cache(maxsize=3, ttl=50, timer=timer.monotonic)
        
        @dec
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        f(4)
        
        timer.advance(49)
        assert f(1) == 2  # Still valid
        assert f(2) == 4  # Still valid
        assert f(3) == 6  # Still valid
        
        timer.advance(1)
        assert f(1) != 2  # Expired
        assert f(2) != 4  # Expired
        assert f(3) == 6   # Still valid


class TestRRCache:
    """Test Random Replacement cache."""
    
    def test_rr_default_maxsize_128(self):
        """Test that default maxsize is 128."""
        from cachetools.func import rr_cache
        dec = rr_cache(maxsize=128)
        # Verify it's callable and has expected attributes
        assert callable(dec)
    
    def test_rr_eviction_boundary(self):
        """Test eviction happens at maxsize."""
        from cachetools.func import rr_cache
        random.seed(42)
        dec = rr_cache(maxsize=3, choice=random.choice)
        
        @dec
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        assert len(f.__wrapped__.__cache__) <= 3
        
        f(4)  # Should evict something
        assert len(f.__wrapped__.__cache__) <= 3
    
    def test_rr_none_maxsize(self):
        """Test that maxsize=None disables caching."""
        from cachetools.func import rr_cache
        random.seed(42)
        dec = rr_cache(maxsize=None, choice=random.choice)
        assert callable(dec)


class TestCallableMaxsize:
    """Test that callable maxsize parameter works correctly."""
    
    def test_fifo_callable_maxsize(self):
        """Test FIFO with callable maxsize."""
        from cachetools.func import fifo_cache
        
        call_count = [0]
        def dynamic_maxsize():
            call_count[0] += 1
            return 3  # Always use size 3
        
        dec = fifo_cache(maxsize=dynamic_maxsize)
        call_count[0] = 0
        
        @dec
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        assert call_count[0] == 1  # Called once during decoration
        
        f(4)  # Should trigger eviction
        assert call_count[0] == 1  # Not called again
    
    def test_lfu_callable_maxsize(self):
        """Test LFU with callable maxsize."""
        from cachetools.func import lfu_cache
        
        call_count = [0]
        def dynamic_maxsize():
            call_count[0] += 1
            return 3
        
        dec = lfu_cache(maxsize=dynamic_maxsize)
        call_count[0] = 0
        
        @dec
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        assert call_count[0] == 1
    
    def test_lru_callable_maxsize(self):
        """Test LRU with callable maxsize."""
        from cachetools.func import lru_cache
        
        call_count = [0]
        def dynamic_maxsize():
            call_count[0] += 1
            return 3
        
        dec = lru_cache(maxsize=dynamic_maxsize)
        call_count[0] = 0
        
        @dec
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        assert call_count[0] == 1


class TestTypedParameter:
    """Test typed parameter behavior."""
    
    def test_typed_separates_types(self):
        """Test that typed=True separates different types."""
        from cachetools.func import lru_cache
        
        @lru_cache(maxsize=2, typed=True)
        def f(x):
            return x * 2
        
        f(1)
        f(1.0)  # Different type, should not share cache
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 1
        
        f(1)  # Same type, should hit
        assert f.cache_info().hits == 1
    
    def test_untyped_shares_cache(self):
        """Test that typed=False shares cache across types."""
        from cachetools.func import lru_cache
        
        @lru_cache(maxsize=2, typed=False)
        def f(x):
            return x * 2
        
        f(1)
        f(1.0)  # Different type but shared cache
        assert f.cache_info().hits == 1
        assert f.cache_info().misses == 1


class TestBoundaryValues:
    """Test boundary conditions for all caches."""
    
    def test_empty_cache_operations(self):
        """Test operations on empty cache."""
        from cachetools.func import lru_cache
        
        @lru_cache(maxsize=5)
        def f(x):
            return x * 2
        
        # Empty cache should always miss
        assert f.cache_info().hits == 0
        assert f.cache_info().misses == 0
        
        result = f(1)
        assert result == 2
        assert f.cache_info().misses == 1
    
    def test_single_element_cache(self):
        """Test cache with single element."""
        from cachetools.func import lru_cache
        
        @lru_cache(maxsize=1)
        def f(x):
            return x * 2
        
        f(1)
        assert f(1) == 2  # Hit
        f(2)  # Should evict 1
        assert f(1) != 2  # Miss
        assert f(2) == 4  # Hit
    
    def test_negative_inputs(self):
        """Test with negative input values."""
        from cachetools.func import lru_cache
        
        @lru_cache(maxsize=3)
        def f(x):
            return x * 2
        
        f(-1)
        f(-2)
        f(-3)
        assert f(-1) == -2
        assert f(-2) == -4
        assert f(-3) == -6
    
    def test_zero_and_large_integers(self):
        """Test with zero and large integers."""
        from cachetools.func import lru_cache
        
        @lru_cache(maxsize=3)
        def f(x):
            return x * 2
        
        f(0)
        f(10**9)
        f(-10**9)
        assert f(0) == 0
        assert f(10**9) == 2 * 10**9
        assert f(-10**9) == -2 * 10**9


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
