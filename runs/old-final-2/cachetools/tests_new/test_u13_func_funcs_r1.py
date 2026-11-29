"""Tests for cachetools.func decorators - exposing bugs in callable maxsize handling."""
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
from cachetools import *
import pytest
from hypothesis import given, strategies as st
import random
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def test_fifo_cache_default_maxsize():
    """Test FIFO cache with default maxsize=128"""

    @fifo_cache
    def func(x):
        return x * 2
    params = func.cache_parameters()
    assert params['maxsize'] == 128
    assert params['typed'] is False

def test_lru_cache_default_maxsize():
    """Test LRU cache with default maxsize=128"""

    @lru_cache
    def func(x):
        return x * 2
    params = func.cache_parameters()
    assert params['maxsize'] == 128
    assert params['typed'] is False

def test_mru_cache_default_maxsize():
    """Test MRU cache with default maxsize=128"""

    @mru_cache
    def func(x):
        return x * 2
    params = func.cache_parameters()
    assert params['maxsize'] == 128
    assert params['typed'] is False

def test_ttl_cache_default_maxsize():
    """Test TTL cache with default maxsize=128"""

    @ttl_cache
    def func(x):
        return x * 2
    params = func.cache_parameters()
    assert params['maxsize'] == 128
    assert params['typed'] is False

def test_fifo_cache_equivalent_calls():
    """Test that default and explicit maxsize produce equivalent behavior"""

    @fifo_cache
    def func1(x):
        return x * 2

    @fifo_cache(maxsize=128)
    def func2(x):
        return x * 2
    assert func1.cache_parameters() == func2.cache_parameters()

def test_lru_cache_equivalent_calls():
    """Test that default and explicit maxsize produce equivalent behavior"""

    @lru_cache
    def func1(x):
        return x * 2

    @lru_cache(maxsize=128)
    def func2(x):
        return x * 2
    assert func1.cache_parameters() == func2.cache_parameters()

def test_mru_cache_equivalent_calls():
    """Test that default and explicit maxsize produce equivalent behavior"""

    @mru_cache
    def func1(x):
        return x * 2

    @mru_cache(maxsize=128)
    def func2(x):
        return x * 2
    assert func1.cache_parameters() == func2.cache_parameters()

def test_ttl_cache_equivalent_calls():
    """Test that default and explicit maxsize produce equivalent behavior"""

    @ttl_cache
    def func1(x):
        return x * 2

    @ttl_cache(maxsize=128)
    def func2(x):
        return x * 2
    assert func1.cache_parameters() == func2.cache_parameters()
