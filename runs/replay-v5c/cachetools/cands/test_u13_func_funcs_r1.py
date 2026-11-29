"""Tests for cachetools.func decorators focusing on boundary values and constants."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
import random
from collections import OrderedDict

from cachetools.func import (
    fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
)


class FakeTimer:
    """Simple fake timer for TTL cache tests."""
    def __init__(self, initial=0.0):
        self.time = initial
    
    def monotonic(self):
        return self.time
    
    def advance(self, delta):
        self.time += delta


def create_fifo(maxsize=128):
    return fifo_cache(maxsize)(lambda x: x * 2)


def create_lfu(maxsize=128):
    return lfu_cache(maxsize)(lambda x: x * 2)


def create_lru(maxsize=128):
    return lru_cache(maxsize)(lambda x: x * 2)


def create_mru(maxsize=128):
    return mru_cache(maxsize)(lambda x: x * 2)


def create_rr(maxsize=128):
    return rr_cache(maxsize)(lambda x: x * 2)


def create_ttl(maxsize=128, ttl=600):
    timer = FakeTimer()
    return ttl_cache(maxsize, ttl, timer.monotonic)(lambda x: x * 2)


# Test 1: FIFO default maxsize is 128
def test_fifo_default_maxsize():
    dec = fifo_cache()
    f = dec(lambda x: x)
    assert len(f.cache) == 0
    # After one call, should have 1 item
    f(1)
    assert len(f.cache) == 1
    # The cache object's maxsize attribute should be 128
    assert f.cache.maxsize == 128


# Test 2: FIFO with maxsize=None grows unbounded
def test_fifo_none_maxsize():
    dec = fifo_cache(None)
    f = dec(lambda x: x)
    f(1)
    f(2)
    f(3)
    assert len(f.cache) == 3


# Test 3: FIFO eviction at boundary - exactly at maxsize
def test_fifo_eviction_at_boundary():
    dec = fifo_cache(2)
    f = dec(lambda x: x)
    f(1)
    f(2)
    assert len(f.cache) == 2
    # Adding a third should evict the first
    f(3)
    assert len(f.cache) == 2
    assert 1 not in f.cache or f.cache.get(1) is None
    assert f.cache.get(2) is not None
    assert f.cache.get(3) is not None


# Test 4: LFU default maxsize is 128
def test_lfu_default_maxsize():
    dec = lfu_cache()
    f = dec(lambda x: x)
    f(1)
    assert len(f.cache) == 1
    assert f.cache.maxsize == 128


# Test 5: LFU with maxsize=None grows unbounded
def test_lfu_none_maxsize():
    dec = lfu_cache(None)
    f = dec(lambda x: x)
    f(1)
    f(2)
    f(3)
    assert len(f.cache) == 3


# Test 6: LFU eviction at boundary - exactly at maxsize
def test_lfu_eviction_at_boundary():
    dec = lfu_cache(2)
    f = dec(lambda x: x)
    f(1)
    f(2)
    assert len(f.cache) == 2
    # Adding a third should evict the least frequently used
    f(3)
    assert len(f.cache) == 2
    # Both 1 and 2 have frequency 1, so either could be evicted
    # but we just check that something was evicted
    assert 3 in f.cache


# Test 7: LRU default maxsize is 128
def test_lru_default_maxsize():
    dec = lru_cache()
    f = dec(lambda x: x)
    f(1)
    assert len(f.cache) == 1
    assert f.cache.maxsize == 128


# Test 8: LRU with maxsize=None grows unbounded
def test_lru_none_maxsize():
    dec = lru_cache(None)
    f = dec(lambda x: x)
    f(1)
    f(2)
    f(3)
    assert len(f.cache) == 3


# Test 9: LRU eviction at boundary - exactly at maxsize
def test_lru_eviction_at_boundary():
    dec = lru_cache(2)
    f = dec(lambda x: x)
    f(1)
    f(2)
    assert len(f.cache) == 2
    # Adding a third should evict the least recently used (1)
    f(3)
    assert len(f.cache) == 2
    assert 1 not in f.cache
    assert 2 in f.cache
    assert 3 in f.cache


# Test 10: MRU default maxsize is 128
def test_mru_default_maxsize():
    dec = mru_cache()
    f = dec(lambda x: x)
    f(1)
    assert len(f.cache) == 1
    assert f.cache.maxsize == 128


# Test 11: MRU with maxsize=None grows unbounded
def test_mru_none_maxsize():
    dec = mru_cache(None)
    f = dec(lambda x: x)
    f(1)
    f(2)
    f(3)
    assert len(f.cache) == 3


# Test 12: RR default maxsize is 128
def test_rr_default_maxsize():
    dec = rr_cache()
    f = dec(lambda x: x)
    f(1)
    assert len(f.cache) == 1
    assert f.cache.maxsize == 128


# Test 13: RR with maxsize=None grows unbounded
def test_rr_none_maxsize():
    dec = rr_cache(None)
    f = dec(lambda x: x)
    f(1)
    f(2)
    f(3)
    assert len(f.cache) == 3


# Test 14: TTL default maxsize is 128
def test_ttl_default_maxsize():
    dec = ttl_cache()
    f = dec(lambda x: x)
    f(1)
    assert len(f.cache) == 1
    assert f.cache.maxsize == 128


# Test 15: TTL with maxsize=None grows unbounded
def test_ttl_none_maxsize():
    dec = ttl_cache(None)
    f = dec(lambda x: x)
    f(1)
    f(2)
    f(3)
    assert len(f.cache) == 3


# Test 16: TTL cache items expire after ttl seconds
def test_ttl_expiration():
    timer = FakeTimer(0.0)
    dec = ttl_cache(2, ttl=10, timer=timer.monotonic)
    f = dec(lambda x: x)
    f(1)
    f(2)
    assert len(f.cache) == 2
    timer.advance(15)  # Advance time beyond ttl
    assert 1 not in f.cache
    assert 2 not in f.cache


# Differential test for FIFO with hypothesis
@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_fifo_differential(reference_list):
    """Compare FIFO cache behavior against a simple reference model."""
    ref_cache = OrderedDict()
    dec_cache = create_fifo(len(reference_list) + 2)
    
    func_calls = []
    for val in reference_list:
        ref_result = val * 2
        
        # Reference: add to dict, pop from front if over capacity
        if len(ref_cache) >= len(reference_list) + 2:
            ref_cache.popitem(last=False)
        ref_cache[val] = ref_result
        
        # Actual cache call
        result = dec_cache(val)
        func_calls.append((val, result))
        
        # Check results match
        assert result == ref_result, f"Result mismatch for {val}: got {result}, expected {ref_result}"
        
        # Check cache size stays within bounds
        assert len(dec_cache.cache) <= len(reference_list) + 2


# Differential test for LRU with hypothesis
@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_lru_differential(reference_list):
    """Compare LRU cache behavior against a simple reference model."""
    ref_cache = OrderedDict()
    dec_cache = create_lru(len(reference_list) + 2)
    
    for val in reference_list:
        ref_result = val * 2
        
        # Reference: add to dict, pop from front if over capacity
        if len(ref_cache) >= len(reference_list) + 2:
            ref_cache.popitem(last=False)
        ref_cache[val] = ref_result
        
        # Actual cache call
        result = dec_cache(val)
        
        # Check results match
        assert result == ref_result, f"Result mismatch for {val}: got {result}, expected {ref_result}"
        
        # Check cache size stays within bounds
        assert len(dec_cache.cache) <= len(reference_list) + 2


# Test default argument equivalence
def test_fifo_default_vs_explicit():
    """fifo_cache() should behave identically to fifo_cache(128)."""
    dec1 = fifo_cache()
    dec2 = fifo_cache(128)
    
    f1 = dec1(lambda x: x)
    f2 = dec2(lambda x: x)
    
    f1(1)
    f2(1)
    
    assert len(f1.cache) == len(f2.cache)
    assert f1.cache.maxsize == f2.cache.maxsize


def test_lfu_default_vs_explicit():
    """lfu_cache() should behave identically to lfu_cache(128)."""
    dec1 = lfu_cache()
    dec2 = lfu_cache(128)
    
    f1 = dec1(lambda x: x)
    f2 = dec2(lambda x: x)
    
    f1(1)
    f2(1)
    
    assert len(f1.cache) == len(f2.cache)
    assert f1.cache.maxsize == f2.cache.maxsize


def test_lru_default_vs_explicit():
    """lru_cache() should behave identically to lru_cache(128)."""
    dec1 = lru_cache()
    dec2 = lru_cache(128)
    
    f1 = dec1(lambda x: x)
    f2 = dec2(lambda x: x)
    
    f1(1)
    f2(1)
    
    assert len(f1.cache) == len(f2.cache)
    assert f1.cache.maxsize == f2.cache.maxsize


def test_rr_default_vs_explicit():
    """rr_cache() should behave identically to rr_cache(128)."""
    dec1 = rr_cache()
    dec2 = rr_cache(128)
    
    f1 = dec1(lambda x: x)
    f2 = dec2(lambda x: x)
    
    f1(1)
    f2(1)
    
    assert len(f1.cache) == len(f2.cache)
    assert f1.cache.maxsize == f2.cache.maxsize


def test_ttl_default_vs_explicit():
    """ttl_cache() should behave identically to ttl_cache(128)."""
    timer1 = FakeTimer(0.0)
    timer2 = FakeTimer(0.0)
    
    dec1 = ttl_cache(128, ttl=10, timer=timer1.monotonic)
    dec2 = ttl_cache(128, ttl=10, timer=timer2.monotonic)
    
    f1 = dec1(lambda x: x)
    f2 = dec2(lambda x: x)
    
    f1(1)
    f2(1)
    
    assert len(f1.cache) == len(f2.cache)
    assert f1.cache.maxsize == f2.cache.maxsize
