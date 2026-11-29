from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache


def test_fifo_none_maxsize():
    """Test FIFO with maxsize=None (unbounded cache)."""
    @fifo_cache(maxsize=None)
    def f(x):
        return x * 2

    assert f(1) == 2
    assert f(2) == 4
    assert len(f.cache_info()) == 0  # No size limit means no eviction


def test_lfu_none_maxsize():
    """Test LFU with maxsize=None (unbounded cache)."""
    @lfu_cache(maxsize=None)
    def f(x):
        return x * 2

    assert f(1) == 2
    assert f(2) == 4
    assert len(f.cache_info()) == 0  # No size limit means no eviction


def test_lru_none_maxsize():
    """Test LRU with maxsize=None (unbounded cache)."""
    @lru_cache(maxsize=None)
    def f(x):
        return x * 2

    assert f(1) == 2
    assert f(2) == 4
    assert len(f.cache_info()) == 0  # No size limit means no eviction


def test_mru_none_maxsize():
    """Test MRU with maxsize=None (unbounded cache)."""
    @mru_cache(maxsize=None)
    def f(x):
        return x * 2

    assert f(1) == 2
    assert f(2) == 4
    assert len(f.cache_info()) == 0  # No size limit means no eviction


def test_rr_none_maxsize():
    """Test RR with maxsize=None (unbounded cache)."""
    @rr_cache(maxsize=None)
    def f(x):
        return x * 2

    assert f(1) == 2
    assert f(2) == 4
    assert len(f.cache_info()) == 0  # No size limit means no eviction


def test_ttl_none_maxsize():
    """Test TTL with maxsize=None (unbounded cache)."""
    from time import monotonic
    
    @ttl_cache(maxsize=None, ttl=600, timer=monotonic)
    def f(x):
        return x * 2

    assert f(1) == 2
    assert f(2) == 4
    assert len(f.cache_info()) == 0  # No size limit means no eviction


def test_fifo_callable_maxsize_boundary():
    """Test FIFO with callable maxsize at boundary."""
    call_count = [0]
    
    def dynamic_maxsize():
        call_count[0] += 1
        return 2  # Always return 2
    
    @fifo_cache(maxsize=dynamic_maxsize)
    def f(x):
        return x * 2
    
    # First call to get the decorator
    result1 = f(1)
    assert result1 == 2
    
    # Second call should trigger eviction due to small maxsize
    result2 = f(2)
    assert result2 == 4
    
    # Third call should hit eviction
    result3 = f(3)
    assert result3 == 6
    
    # The dynamic function should have been called multiple times
    assert call_count[0] >= 3


def test_lfu_callable_maxsize_boundary():
    """Test LFU with callable maxsize at boundary."""
    call_count = [0]
    
    def dynamic_maxsize():
        call_count[0] += 1
        return 2  # Always return 2
    
    @lfu_cache(maxsize=dynamic_maxsize)
    def f(x):
        return x * 2
    
    result1 = f(1)
    assert result1 == 2
    
    result2 = f(2)
    assert result2 == 4
    
    result3 = f(3)
    assert result3 == 6
    
    assert call_count[0] >= 3


def test_lru_callable_maxsize_boundary():
    """Test LRU with callable maxsize at boundary."""
    call_count = [0]
    
    def dynamic_maxsize():
        call_count[0] += 1
        return 2  # Always return 2
    
    @lru_cache(maxsize=dynamic_maxsize)
    def f(x):
        return x * 2
    
    result1 = f(1)
    assert result1 == 2
    
    result2 = f(2)
    assert result2 == 4
    
    result3 = f(3)
    assert result3 == 6
    
    assert call_count[0] >= 3


def test_rr_callable_maxsize_boundary():
    """Test RR with callable maxsize at boundary."""
    call_count = [0]
    
    def dynamic_maxsize():
        call_count[0] += 1
        return 2  # Always return 2
    
    @rr_cache(maxsize=dynamic_maxsize)
    def f(x):
        return x * 2
    
    result1 = f(1)
    assert result1 == 2
    
    result2 = f(2)
    assert result2 == 4
    
    result3 = f(3)
    assert result3 == 6
    
    assert call_count[0] >= 3


def test_ttl_callable_maxsize_boundary():
    """Test TTL with callable maxsize at boundary."""
    from time import monotonic
    
    call_count = [0]
    
    def dynamic_maxsize():
        call_count[0] += 1
        return 2  # Always return 2
    
    @ttl_cache(maxsize=dynamic_maxsize, ttl=600, timer=monotonic)
    def f(x):
        return x * 2
    
    result1 = f(1)
    assert result1 == 2
    
    result2 = f(2)
    assert result2 == 4
    
    result3 = f(3)
    assert result3 == 6
    
    assert call_count[0] >= 3


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_fifo_model_consistency(i, j):
    """Test FIFO model consistency with random inputs."""
    @fifo_cache(maxsize=5)
    def f(x):
        return x * 2 + i + j
    
    results = []
    for k in range(10):
        val = k
        results.append((val, f(val)))
    
    # Verify all results are correct
    for val, expected in results:
        assert f(val) == expected


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_lfu_model_consistency(i, j):
    """Test LFU model consistency with random inputs."""
    @lfu_cache(maxsize=5)
    def f(x):
        return x * 2 + i + j
    
    results = []
    for k in range(10):
        val = k
        results.append((val, f(val)))
    
    # Verify all results are correct
    for val, expected in results:
        assert f(val) == expected


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_lru_model_consistency(i, j):
    """Test LRU model consistency with random inputs."""
    @lru_cache(maxsize=5)
    def f(x):
        return x * 2 + i + j
    
    results = []
    for k in range(10):
        val = k
        results.append((val, f(val)))
    
    # Verify all results are correct
    for val, expected in results:
        assert f(val) == expected


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_mru_model_consistency(i, j):
    """Test MRU model consistency with random inputs."""
    @mru_cache(maxsize=5)
    def f(x):
        return x * 2 + i + j
    
    results = []
    for k in range(10):
        val = k
        results.append((val, f(val)))
    
    # Verify all results are correct
    for val, expected in results:
        assert f(val) == expected


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_rr_model_consistency(i, j):
    """Test RR model consistency with random inputs."""
    @rr_cache(maxsize=5)
    def f(x):
        return x * 2 + i + j
    
    results = []
    for k in range(10):
        val = k
        results.append((val, f(val)))
    
    # Verify all results are correct
    for val, expected in results:
        assert f(val) == expected


@given(st.integers(min_value=0, max_value=5), st.integers(min_value=0, max_value=5))
def test_ttl_model_consistency(i, j):
    """Test TTL model consistency with random inputs."""
    from time import monotonic
    
    @ttl_cache(maxsize=5, ttl=600, timer=monotonic)
    def f(x):
        return x * 2 + i + j
    
    results = []
    for k in range(10):
        val = k
        results.append((val, f(val)))
    
    # Verify all results are correct
    for val, expected in results:
        assert f(val) == expected
