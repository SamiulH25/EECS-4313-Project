from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

def test_popitem_returns_least_frequently_used():
    """Test that popitem returns the least frequently used item."""
    cache = LFUCache(maxsize=3)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    key, value = cache.popitem()
    assert key in [1, 2, 3]
    assert value in [10, 20, 30]
    cache = LFUCache(maxsize=3)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    cache[1]
    cache[1]
    cache[2]
    key, value = cache.popitem()
    assert key == 3
    assert value == 30
