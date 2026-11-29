from cachetools import *
import pytest
import hypothesis
from hypothesis import given, strategies as st
import random
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache

def dummy_func(*args, **kwargs):
    """A simple function to test cache decorators."""
    return sum(args) + sum(kwargs.values())

def _call_ttl_decorator(decorator, maxsize, ttl, typed=False):
    """Call ttl_cache with given parameters."""
    if callable(maxsize):
        return decorator(maxsize=maxsize, ttl=ttl, typed=typed)(dummy_func)
    else:
        return decorator(maxsize=maxsize, ttl=ttl, typed=typed)(dummy_func)

def _build_reference_cache(calls):
    """Build a reference dict cache for testing."""
    cache = {}
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
        else:
            cache[key] = 1
    return cache

def _build_fifo_reference(calls, maxsize):
    """Build reference FIFO cache behavior."""
    cache = {}
    order = []
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
            order.remove(key)
            order.append(key)
        else:
            cache[key] = 1
            order.append(key)
        if len(order) > maxsize:
            order.pop(0)
    return (cache, order)

def _build_lru_reference(calls, maxsize):
    """Build reference LRU cache behavior."""
    cache = {}
    order = []
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
            order.remove(key)
            order.append(key)
        else:
            cache[key] = 1
            order.append(key)
        if len(order) > maxsize:
            order.pop(0)
    return (cache, order)

def _build_mru_reference(calls, maxsize):
    """Build reference MRU cache behavior."""
    cache = {}
    order = []
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
            order.append(key)
            order.remove(key)
        else:
            cache[key] = 1
            order.append(key)
        if len(order) > maxsize:
            order.pop()
    return (cache, order)

def _build_rr_reference(calls, maxsize):
    """Build reference RR cache behavior (random, so we just check key presence)."""
    cache = {}
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
        else:
            cache[key] = 1
    return cache

def _build_lfu_reference(calls, maxsize):
    """Build reference LFU cache behavior."""
    cache = {}
    order = []
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
        else:
            cache[key] = 1
            order.append(key)
        if len(order) > maxsize:
            order.pop(0)
    return (cache, order)

def _build_ttl_reference(calls, maxsize, timer, ttl):
    """Build reference TTL cache behavior."""
    cache = {}
    for call in calls:
        key = call[0]
        if key in cache:
            cache[key] += 1
        else:
            cache[key] = 1
    return cache

def test_fifo_cache_maxsize_callable():
    """Test FIFO cache when maxsize is callable (decorator pattern)."""
    decorator = fifo_cache
    result = decorator(dummy_func)
    assert result.cache_parameters()['maxsize'] == 128

def test_lru_cache_maxsize_callable():
    """Test LRU cache when maxsize is callable (decorator pattern)."""
    decorator = lru_cache
    result = decorator(dummy_func)
    assert result.cache_parameters()['maxsize'] == 128

def test_mru_cache_maxsize_callable():
    """Test MRU cache when maxsize is callable (decorator pattern)."""
    decorator = mru_cache
    result = decorator(dummy_func)
    assert result.cache_parameters()['maxsize'] == 128

def test_ttl_cache_maxsize_callable():
    """Test TTL cache when maxsize is callable (decorator pattern)."""
    decorator = ttl_cache
    result = decorator(dummy_func)
    assert result.cache_parameters()['maxsize'] == 128
