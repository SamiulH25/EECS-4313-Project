"""Test LFUCache with focus on risk points in __getitem__, __setitem__, __delitem__, popitem."""
from cachetools import *
import pytest
from hypothesis import given, strategies as st
import collections
from cachetools import LFUCache

def test_lfu_getitem_increments_counter():
    """Test that __getitem__ increments the frequency counter for existing keys."""
    cache = LFUCache(maxsize=3)
    cache[1] = 10
    _ = cache[1]
    _ = cache[1]
    cache[2] = 20
    cache[3] = 30
    cache[4] = 40
    assert 1 in cache

def test_lfu_popitem_with_different_frequencies():
    """Test that popitem returns the item with lowest frequency."""
    cache = LFUCache(maxsize=3)
    cache[1] = 10
    cache[1]
    cache[1]
    cache[2] = 20
    cache[3] = 30
    popped = cache.popitem()
    assert popped[0] in (2, 3), f'Expected 2 or 3, got {popped[0]}'
