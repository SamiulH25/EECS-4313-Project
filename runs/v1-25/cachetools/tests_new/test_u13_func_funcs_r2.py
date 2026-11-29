import pytest
from hypothesis import given, strategies as st
import collections
from functools import lru_cache as std_lru_cache

class DecoratorTestMixin:

    def decorator(self, maxsize, **kwargs):
        return self.DECORATOR(maxsize, **kwargs)

def test_lfu_cache_eviction_order():
    """Test LFU eviction removes least frequently used entries first."""
    from cachetools.func import lfu_cache

    @lfu_cache(3)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    func(1)
    func(2)
    func(4)
    assert func(4) != 8
    assert func(1) == 2
    assert func.cache_info().misses >= 1

def test_lru_cache_eviction_order():
    """Test LRU eviction removes least recently used entries first."""
    from cachetools.func import lru_cache

    @lru_cache(3)
    def func(x):
        return x * 2
    func(1)
    func(2)
    func(3)
    func(4)
    assert func(1) != 2
    assert func(2) == 4
    assert func.cache_info().misses >= 1

def test_mru_cache_deprecation_warning():
    """Test that mru_cache issues deprecation warning."""
    from cachetools.func import mru_cache
    with pytest.warns(DeprecationWarning, match='@mru_cache is deprecated'):

        @mru_cache(3)
        def func(x):
            return x * 2
    assert func(1) == 2
    assert func.cache_parameters()['maxsize'] == 128

def test_ttl_cache_with_fake_timer():
    """Test TTL cache eviction based on time with fake timer."""
    from cachetools.func import ttl_cache

    class FakeTimer:

        def __init__(self):
            self.time = 0.0

        def monotonic(self):
            return self.time
    fake_time = FakeTimer()

    @ttl_cache(2, ttl=10, timer=fake_time.monotonic)
    def func(x):
        return x * 2
    func(1)
    func(2)
    fake_time.time = 5
    assert func(1) == 2
    fake_time.time = 15
    assert func(1) != 2
    assert func.cache_info().misses >= 1
