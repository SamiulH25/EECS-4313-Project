"""Tests for cachetools.func decorators to expose injected bugs at risk points."""
from cachetools import *
from cachetools.func import fifo_cache, lfu_cache, lru_cache, mru_cache, rr_cache, ttl_cache
import pytest
from hypothesis import given, settings
import hypothesis.strategies as st
import cachetools.func

class TestCallableMaxsizeBugPattern:
    """Tests for the pattern where callable(maxsize) leads to wrong constants."""

    def test_lfu_callable_uses_correct_limit(self):
        """lfu_cache with callable maxsize should use correct limit."""

        def get_size():
            return 127
        dec = cachetools.func.lfu_cache(get_size)
        assert dec.cache_parameters()['maxsize'] == 127

    def test_lru_callable_uses_correct_limit(self):
        """lru_cache with callable maxsize should use correct limit."""

        def get_size():
            return 127
        dec = cachetools.func.lru_cache(get_size)
        assert dec.cache_parameters()['maxsize'] == 127

    def test_rr_callable_uses_correct_limit(self):
        """rr_cache with callable maxsize should use correct limit."""

        def get_size():
            return 127
        dec = cachetools.func.rr_cache(get_size)
        assert dec.cache_parameters()['maxsize'] == 127

    def test_ttl_callable_uses_correct_limit(self):
        """ttl_cache with callable maxsize should use correct limit."""

        def get_size():
            return 127
        dec = cachetools.func.ttl_cache(get_size)
        assert dec.cache_parameters()['maxsize'] == 127
