"""Tests for cachetools.cachedmethod decorator - exposing bugs at risk points."""
from cachetools import cachedmethod
from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
from cachetools import LRUCache, cachedmethod, keys

class TestCachedmethodBasic:
    """Test basic caching behavior without lock."""

    def test_cachedmethod_clear_with_none_cache_is_noop(self):
        """Test that clear() handles None cache gracefully (no crash)."""
        call_count = [0]

        @cachedmethod(lambda self: None)
        def get_value(self, x):
            call_count[0] += 1
            return x * 2
        obj = object()
        get_value(obj, 5)
        clear_method = get_value.cache_clear
        clear_method(obj)
        result = get_value(obj, 5)
        assert result == 10

class TestCachedmethodWithLock:
    """Test caching with lock parameter."""

    def test_lock_path_clear_with_none_cache(self):
        """Test that clear() handles None cache with lock gracefully."""
        call_count = [0]

        @cachedmethod(lambda self: None, lock=lambda self: self)
        def get_value(self, x):
            call_count[0] += 1
            return x * 2
        obj = object()
        get_value(obj, 5)
        clear_method = get_value.cache_clear
        clear_method(obj)
        result = get_value(obj, 5)
        assert result == 10

class TestCachedmethodClearWithLockNone:
    """Test clear method when lock is None."""

    def test_clear_without_lock_handles_none_cache(self):
        """Test that clear works when lock is None and cache is None."""
        call_count = [0]

        @cachedmethod(lambda self: None)
        def get_value(self, x):
            call_count[0] += 1
            return x
        obj = object()
        get_value(obj, 5)
        clear_method = get_value.cache_clear
        clear_method(obj)
        result = get_value(obj, 5)
        assert result == 5
        assert call_count[0] == 2
