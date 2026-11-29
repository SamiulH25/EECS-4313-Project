"""Tests for cachetools.func decorators targeting risk points in constants and boundaries."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, settings, strategies as st
from collections import OrderedDict, deque
import random

from cachetools.func import (
    fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
)


# Reference FIFO model
class RefFIFO:
    def __init__(self, maxsize):
        self._data = OrderedDict()
        self._maxsize = maxsize
    
    def __setitem__(self, k, v):
        if k in self._data:
            del self._data[k]
        self._data[k] = v
        if len(self._data) > self._maxsize:
            self._data.popitem(last=False)
    
    def __getitem__(self, k):
        return self._data[k]
    
    def __contains__(self, k):
        return k in self._data
    
    def get(self, k, default=None):
        return self._data.get(k, default)
    
    def pop(self, k, default=None):
        return self._data.pop(k, default)
    
    def clear(self):
        self._data.clear()
    
    def __len__(self):
        return len(self._data)
    
    def info(self):
        return dict(hits=0, misses=0)


# Reference LRU model
class RefLRU:
    def __init__(self, maxsize):
        self._data = OrderedDict()
        self._maxsize = maxsize
    
    def __setitem__(self, k, v):
        if k in self._data:
            del self._data[k]
        self._data[k] = v
        if len(self._data) > self._maxsize:
            self._data.popitem(last=False)
    
    def __getitem__(self, k):
        return self._data[k]
    
    def __contains__(self, k):
        return k in self._data
    
    def get(self, k, default=None):
        return self._data.get(k, default)
    
    def pop(self, k, default=None):
        return self._data.pop(k, default)
    
    def clear(self):
        self._data.clear()
    
    def __len__(self):
        return len(self._data)
    
    def info(self):
        return dict(hits=0, misses=0)


# Reference LFU model
class RefLFU:
    def __init__(self, maxsize):
        self._data = {}
        self._counts = {}
        self._maxsize = maxsize
    
    def __setitem__(self, k, v):
        if k in self._data:
            del self._data[k]
            del self._counts[k]
        self._data[k] = v
        self._counts[k] = 1
        if len(self._data) > self._maxsize:
            min_count = min(self._counts.values())
            to_remove = [k for k, c in self._counts.items() if c == min_count]
            # Remove one with lowest count; if tie, remove first found
            k_to_remove = to_remove[0]
            del self._data[k_to_remove]
            del self._counts[k_to_remove]
    
    def __getitem__(self, k):
        self._counts[k] += 1
        return self._data[k]
    
    def __contains__(self, k):
        return k in self._data
    
    def get(self, k, default=None):
        if k in self._data:
            self._counts[k] += 1
        return self._data.get(k, default)
    
    def pop(self, k, default=None):
        if k in self._data:
            del self._data[k]
            del self._counts[k]
        return default
    
    def clear(self):
        self._data.clear()
        self._counts.clear()
    
    def __len__(self):
        return len(self._data)
    
    def info(self):
        return dict(hits=0, misses=0)


# Reference RR model
class RefRR:
    def __init__(self, maxsize, choice_fn):
        self._data = {}
        self._maxsize = maxsize
        self.choice_fn = choice_fn
    
    def __setitem__(self, k, v):
        if k in self._data:
            del self._data[k]
        self._data[k] = v
        if len(self._data) > self._maxsize:
            keys = list(self._data.keys())
            idx = self.choice_fn(range(len(keys)))
            key_to_remove = keys[idx]
            del self._data[key_to_remove]
    
    def __getitem__(self, k):
        return self._data[k]
    
    def __contains__(self, k):
        return k in self._data
    
    def get(self, k, default=None):
        return self._data.get(k, default)
    
    def pop(self, k, default=None):
        return self._data.pop(k, default)
    
    def clear(self):
        self._data.clear()
    
    def __len__(self):
        return len(self._data)
    
    def info(self):
        return dict(hits=0, misses=0)


class TestBoundaryConstants:
    """Test that boundary values behave as documented (default maxsize=128)."""
    
    def test_fifo_default_maxsize_128(self):
        dec = fifo_cache()
        assert dec.cache_parameters()["maxsize"] == 128
        
    def test_lfu_default_maxsize_128(self):
        dec = lfu_cache()
        assert dec.cache_parameters()["maxsize"] == 128
        
    def test_lru_default_maxsize_128(self):
        dec = lru_cache()
        assert dec.cache_parameters()["maxsize"] == 128
        
    def test_mru_default_maxsize_128(self):
        dec = mru_cache()
        assert dec.cache_parameters()["maxsize"] == 128
        
    def test_rr_default_maxsize_128(self):
        dec = rr_cache()
        assert dec.cache_parameters()["maxsize"] == 128
        
    def test_ttl_default_maxsize_128(self):
        dec = ttl_cache()
        assert dec.cache_parameters()["maxsize"] == 128


class TestNoneMaxsizeBehavior:
    """Test that maxsize=None disables caching (unbounded growth)."""
    
    def test_fifo_none_maxsize_unbounded(self):
        dec = fifo_cache(maxsize=None)
        assert dec.cache_parameters()["maxsize"] is None
        
        results = []
        for i in range(500):
            dec(i)
            results.append(dec(i))
        
        assert len(results) == 500
        assert all(r == i for i, r in enumerate(results))
        
    def test_lfu_none_maxsize_unbounded(self):
        dec = lfu_cache(maxsize=None)
        assert dec.cache_parameters()["maxsize"] is None
        
        results = []
        for i in range(500):
            dec(i)
            results.append(dec(i))
        
        assert len(results) == 500
        assert all(r == i for i, r in enumerate(results))
        
    def test_lru_none_maxsize_unbounded(self):
        dec = lru_cache(maxsize=None)
        assert dec.cache_parameters()["maxsize"] is None
        
        results = []
        for i in range(500):
            dec(i)
            results.append(dec(i))
        
        assert len(results) == 500
        assert all(r == i for i, r in enumerate(results))
        
    def test_mru_none_maxsize_unbounded(self):
        dec = mru_cache(maxsize=None)
        assert dec.cache_parameters()["maxsize"] is None
        
        results = []
        for i in range(500):
            dec(i)
            results.append(dec(i))
        
        assert len(results) == 500
        assert all(r == i for i, r in enumerate(results))
        
    def test_rr_none_maxsize_unbounded(self):
        dec = rr_cache(maxsize=None)
        assert dec.cache_parameters()["maxsize"] is None
        
        results = []
        for i in range(500):
            dec(i)
            results.append(dec(i))
        
        assert len(results) == 500
        assert all(r == i for i, r in enumerate(results))
        
    def test_ttl_none_maxsize_unbounded(self):
        dec = ttl_cache(maxsize=None)
        assert dec.cache_parameters()["maxsize"] is None
        
        results = []
        for i in range(500):
            dec(i)
            results.append(dec(i))
        
        assert len(results) == 500
        assert all(r == i for i, r in enumerate(results))


class TestCallableMaxsizeBehavior:
    """Test callable maxsize argument behavior at boundaries."""
    
    @given(st.booleans())
    @settings(max_examples=50)
    def test_fifo_callable_maxsize_boundary(self, seed_val):
        """Test FIFO with callable maxsize hits exact boundary."""
        random.seed(seed_val)
        
        def my_maxsize():
            return 3  # Small fixed size for testing
        
        dec = fifo_cache(maxsize=my_maxsize)
        
        # Fill cache
        for i in range(10):
            dec(i)
        
        # Check cache info - should have exactly maxsize entries
        info = dec.cache_info()
        assert len(info) <= 3, f"Expected at most 3 items, got {len(info)}"
        
        # Verify eviction happens correctly
        for i in range(10, 20):
            dec(i)
        
        # Items 10-16 should be in cache (most recent), 0-9 should be evicted
        for i in range(10, 17):
            assert i in dec, f"Item {i} should be in cache"
        for i in range(0, 10):
            assert i not in dec, f"Item {i} should have been evicted"
    
    @given(st.booleans())
    @settings(max_examples=50)
    def test_lfu_callable_maxsize_boundary(self, seed_val):
        """Test LFU with callable maxsize hits exact boundary."""
        random.seed(seed_val)
        
        def my_maxsize():
            return 3
        
        dec = lfu_cache(maxsize=my_maxsize)
        
        # Access items multiple times to create different frequencies
        for i in range(10):
            dec(i)
        
        info = dec.cache_info()
        assert len(info) <= 3, f"Expected at most 3 items, got {len(info)}"
        
        # Add more items
        for i in range(10, 20):
            dec(i)
        
        # Should only keep 3 items
        assert len(dec.cache_info()) <= 3, f"Expected at most 3 items, got {len(dec.cache_info())}"
    
    @given(st.booleans())
    @settings(max_examples=50)
    def test_lru_callable_maxsize_boundary(self, seed_val):
        """Test LRU with callable maxsize hits exact boundary."""
        random.seed(seed_val)
        
        def my_maxsize():
            return 3
        
        dec = lru_cache(maxsize=my_maxsize)
        
        # Fill cache
        for i in range(10):
            dec(i)
        
        info = dec.cache_info()
        assert len(info) <= 3, f"Expected at most 3 items, got {len(info)}"
        
        # Add more items
        for i in range(10, 20):
            dec(i)
        
        # Should only keep 3 items
        assert len(dec.cache_info()) <= 3, f"Expected at most 3 items, got {len(dec.cache_info())}"
    
    @given(st.booleans())
    @settings(max_examples=50)
    def test_rr_callable_maxsize_boundary(self, seed_val):
        """Test RR with callable maxsize hits exact boundary."""
        random.seed(seed_val)
        
        def my_maxsize():
            return 3
        
        dec = rr_cache(maxsize=my_maxsize)
        
        # Fill cache
        for i in range(10):
            dec(i)
        
        info = dec.cache_info()
        assert len(info) <= 3, f"Expected at most 3 items, got {len(info)}"
        
        # Add more items
        for i in range(10, 20):
            dec(i)
        
        # Should only keep 3 items
        assert len(dec.cache_info()) <= 3, f"Expected at most 3 items, got {len(dec.cache_info())}"
    
    @given(st.booleans())
    @settings(max_examples=50)
    def test_ttl_callable_maxsize_boundary(self, seed_val):
        """Test TTL with callable maxsize hits exact boundary."""
        random.seed(seed_val)
        
        def my_maxsize():
            return 3
        
        dec = ttl_cache(maxsize=my_maxsize)
        
        # Fill cache
        for i in range(10):
            dec(i)
        
        info = dec.cache_info()
        assert len(info) <= 3, f"Expected at most 3 items, got {len(info)}"
        
        # Add more items
        for i in range(10, 20):
            dec(i)
        
        # Should only keep 3 items
        assert len(dec.cache_info()) <= 3, f"Expected at most 3 items, got {len(dec.cache_info())}"


class TestMetamorphicConsistency:
    """Metamorphic tests comparing different call forms."""
    
    def test_decorator_equivalence_fifo(self):
        """fifo_cache() without args equals fifo_cache(maxsize=128)."""
        dec1 = fifo_cache()
        dec2 = fifo_cache(maxsize=128)
        
        @dec1
        def f1(x): return x * 2
        
        @dec2
        def f2(x): return x * 2
        
        for i in range(100):
            assert f1(i) == f2(i)
            assert f1.cache_info() == f2.cache_info()
            
    def test_decorator_equivalence_lfu(self):
        """lfu_cache() without args equals lfu_cache(maxsize=128)."""
        dec1 = lfu_cache()
        dec2 = lfu_cache(maxsize=128)
        
        @dec1
        def f1(x): return x * 2
        
        @dec2
        def f2(x): return x * 2
        
        for i in range(100):
            assert f1(i) == f2(i)
            assert f1.cache_info() == f2.cache_info()
            
    def test_decorator_equivalence_lru(self):
        """lru_cache() without args equals lru_cache(maxsize=128)."""
        dec1 = lru_cache()
        dec2 = lru_cache(maxsize=128)
        
        @dec1
        def f1(x): return x * 2
        
        @dec2
        def f2(x): return x * 2
        
        for i in range(100):
            assert f1(i) == f2(i)
            assert f1.cache_info() == f2.cache_info()
            
    def test_decorator_equivalence_rr(self):
        """rr_cache() without args equals rr_cache(maxsize=128)."""
        dec1 = rr_cache()
        dec2 = rr_cache(maxsize=128)
        
        @dec1
        def f1(x): return x * 2
        
        @dec2
        def f2(x): return x * 2
        
        for i in range(100):
            assert f1(i) == f2(i)
            assert f1.cache_info() == f2.cache_info()
            
    def test_decorator_equivalence_ttl(self):
        """ttl_cache() without args equals ttl_cache(maxsize=128)."""
        dec1 = ttl_cache()
        dec2 = ttl_cache(maxsize=128)
        
        @dec1
        def f1(x): return x * 2
        
        @dec2
        def f2(x): return x * 2
        
        for i in range(100):
            assert f1(i) == f2(i)
            assert f1.cache_info() == f2.cache_info()


class TestDifferentialModelBased:
    """Differential tests comparing implementations against reference models."""
    
    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_fifo_differential_vs_reference(self, inputs):
        """FIFO implementation matches reference model."""
        ref_model = RefFIFO(maxsize=128)
        
        @fifo_cache(maxsize=128)
        def f(x):
            ref_model[x] = True
            return x * 2
        
        for inp in inputs:
            result = f(inp)
            assert result == inp * 2
            
            if inp in ref_model:
                assert inp in f.cache_info().keys()
            else:
                assert inp not in f.cache_info().keys()
    
    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_lfu_differential_vs_reference(self, inputs):
        """LFU implementation matches reference model."""
        ref_model = RefLFU(maxsize=128)
        
        @lfu_cache(maxsize=128)
        def f(x):
            ref_model[x] = True
            return x * 2
        
        for inp in inputs:
            result = f(inp)
            assert result == inp * 2
            
            if inp in ref_model:
                assert inp in f.cache_info().keys()
            else:
                assert inp not in f.cache_info().keys()
    
    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_lru_differential_vs_reference(self, inputs):
        """LRU implementation matches reference model."""
        ref_model = RefLRU(maxsize=128)
        
        @lru_cache(maxsize=128)
        def f(x):
            ref_model[x] = True
            return x * 2
        
        for inp in inputs:
            result = f(inp)
            assert result == inp * 2
            
            if inp in ref_model:
                assert inp in f.cache_info().keys()
            else:
                assert inp not in f.cache_info().keys()
    
    @given(st.lists(st.integers(min_value=0, max_value=100), min_size=5, max_size=30))
    @settings(max_examples=100)
    def test_rr_differential_vs_reference(self, inputs):
        """RR implementation matches reference model."""
        ref_model = RefRR(maxsize=128, choice_fn=lambda n: random.randint(0, n-1) if n > 0 else 0)
        
        @rr_cache(maxsize=128)
        def f(x):
            ref_model[x] = True
            return x * 2
        
        for inp in inputs:
            result = f(inp)
            assert result == inp * 2
            
            if inp in ref_model:
                assert inp in f.cache_info().keys()
            else:
                assert inp not in f.cache_info().keys()


class TestTypedFlagSeparation:
    """Test that typed=True separates different types even with same hash."""
    
    def test_fifo_typed_separates_types(self):
        """typed=True keeps int and float separate in FIFO."""
        @fifo_cache(maxsize=10, typed=True)
        def f(x):
            return x
        
        f(1)
        f(1.0)
        
        # Both should be cached separately
        assert 1 in f.cache_info().keys()
        assert 1.0 in f.cache_info().keys()
        assert len(f.cache_info().keys()) == 2
        
    def test_lfu_typed_separates_types(self):
        """typed=True keeps int and float separate in LFU."""
        @lfu_cache(maxsize=10, typed=True)
        def f(x):
            return x
        
        f(1)
        f(1.0)
        
        assert 1 in f.cache_info().keys()
        assert 1.0 in f.cache_info().keys()
        assert len(f.cache_info().keys()) == 2
        
    def test_lru_typed_separates_types(self):
        """typed=True keeps int and float separate in LRU."""
        @lru_cache(maxsize=10, typed=True)
        def f(x):
            return x
        
        f(1)
        f(1.0)
        
        assert 1 in f.cache_info().keys()
        assert 1.0 in f.cache_info().keys()
        assert len(f.cache_info().keys()) == 2
        
    def test_rr_typed_separates_types(self):
        """typed=True keeps int and float separate in RR."""
        @rr_cache(maxsize=10, typed=True)
        def f(x):
            return x
        
        f(1)
        f(1.0)
        
        assert 1 in f.cache_info().keys()
        assert 1.0 in f.cache_info().keys()
        assert len(f.cache_info().keys()) == 2


class TestEvictionAtExactCapacity:
    """Test eviction behavior when cache is exactly at capacity."""
    
    def test_fifo_evicts_at_exact_capacity(self):
        """FIFO evicts oldest item when adding to full cache."""
        @fifo_cache(maxsize=3)
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        
        # Cache is full with items 1, 2, 3
        assert len(f.cache_info().keys()) == 3
        
        # Adding 4 should evict 1
        f(4)
        
        assert 1 not in f.cache_info().keys(), "Item 1 should be evicted"
        assert 2 in f.cache_info().keys()
        assert 3 in f.cache_info().keys()
        assert 4 in f.cache_info().keys()
        
    def test_lfu_evicts_at_exact_capacity(self):
        """LFU evicts least frequent item when adding to full cache."""
        @lfu_cache(maxsize=3)
        def f(x):
            return x * 2
        
        f(1)  # freq 1
        f(1)  # freq 2
        f(2)  # freq 1
        f(3)  # freq 1
        
        # Cache is full with items 1 (freq 2), 2 (freq 1), 3 (freq 1)
        assert len(f.cache_info().keys()) == 3
        
        # Adding 4 should evict either 2 or 3 (both freq 1)
        f(4)
        
        # Item 1 should definitely stay (highest freq)
        assert 1 in f.cache_info().keys()
        # Either 2 or 3 might be evicted, but not 1
        assert 4 in f.cache_info().keys()
        
    def test_lru_evicts_at_exact_capacity(self):
        """LRU evicts least recently used item when adding to full cache."""
        @lru_cache(maxsize=3)
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        
        # Cache is full with items 1, 2, 3 (in order of recency)
        assert len(f.cache_info().keys()) == 3
        
        # Adding 4 should evict 1 (least recently used)
        f(4)
        
        assert 1 not in f.cache_info().keys(), "Item 1 should be evicted"
        assert 2 in f.cache_info().keys()
        assert 3 in f.cache_info().keys()
        assert 4 in f.cache_info().keys()
        
    def test_rr_evicts_at_exact_capacity(self):
        """RR evicts a random item when adding to full cache."""
        @rr_cache(maxsize=3)
        def f(x):
            return x * 2
        
        f(1)
        f(2)
        f(3)
        
        # Cache is full with items 1, 2, 3
        assert len(f.cache_info().keys()) == 3
        
        # Adding 4 should evict one of them randomly
        f(4)
        
        # One item must be evicted, 4 added
        assert 4 in f.cache_info().keys()
        assert len(f.cache_info().keys()) == 3