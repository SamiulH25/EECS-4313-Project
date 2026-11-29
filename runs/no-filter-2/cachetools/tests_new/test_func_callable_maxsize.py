"""Test callable maxsize bug in decorators."""
import pytest
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_callable_maxsize():
    """FIFO cache with callable maxsize should use the callable's return value."""
    call_count = [0]

    def maxsize():
        call_count[0] += 1
        return 2

    @fifo_cache(maxsize=maxsize)
    def f(x):
        return x * x
    assert f(1) == 1
    assert f(2) == 4
    assert f(3) == 9

def test_lfu_callable_maxsize():
    """LFU cache with callable maxsize should use the callable's return value."""
    call_count = [0]

    def maxsize():
        call_count[0] += 1
        return 2

    @lfu_cache(maxsize=maxsize)
    def f(x):
        return x * x
    assert f(1) == 1
    assert f(2) == 4
    assert f(3) == 9
    assert f(3) == 9

def test_lru_callable_maxsize():
    """LRU cache with callable maxsize should use the callable's return value."""
    call_count = [0]

    def maxsize():
        call_count[0] += 1
        return 2

    @lru_cache(maxsize=maxsize)
    def f(x):
        return x * x
    assert f(1) == 1
    assert f(2) == 4
    assert f(3) == 9
    assert f(3) == 9

def test_mru_callable_maxsize():
    """MRU cache with callable maxsize should use the callable's return value."""
    call_count = [0]

    def maxsize():
        call_count[0] += 1
        return 2

    @mru_cache(maxsize=maxsize)
    def f(x):
        return x * x
    assert f(1) == 1
    assert f(2) == 4
    assert f(3) == 9
    assert f(3) == 9

def test_rr_callable_maxsize():
    """RR cache with callable maxsize should use the callable's return value."""
    call_count = [0]

    def maxsize():
        call_count[0] += 1
        return 2

    @rr_cache(maxsize=maxsize)
    def f(x):
        return x * x
    assert f(1) == 1
    assert f(2) == 4
    assert f(3) == 9
    assert f(3) == 9

def test_ttl_callable_maxsize():
    """TTL cache with callable maxsize should use the callable's return value."""
    call_count = [0]

    def maxsize():
        call_count[0] += 1
        return 2

    @ttl_cache(maxsize=maxsize)
    def f(x):
        return x * x
    assert f(1) == 1
    assert f(2) == 4
    assert f(3) == 9
    assert f(3) == 9
