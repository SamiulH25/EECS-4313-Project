"""Tests for TLRUCache boundary conditions and risk points."""
from cachetools import *
from cachetools import TLRUCache
import pytest
from hypothesis import given, strategies as st

class FakeTimer:
    """A timer that returns a fixed value for testing."""

    def __init__(self, value):
        self.value = value

    def __call__(self):
        return self.value

    def __enter__(self):
        return self.value

    def __exit__(self, *args):
        pass

def test_expire_below_boundary():
    """Item should NOT be expired when timer is below expires."""
    timer = FakeTimer(99)
    cache = TLRUCache(maxsize=10, ttu=lambda k, v, t: t + 10, timer=timer)
    cache['key'] = 'value'
    result = list(cache.expire())
    assert result == []
    assert 'key' in cache
