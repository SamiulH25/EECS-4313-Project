from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUPopitem:

    def test_popitem_returns_least_frequently_used(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        for _ in range(3):
            c['a']
        c['b']
        result = c.popitem()
        assert result[0] == 'b'

class TestLFUBoundaryConditions:

    def test_eviction_order_with_different_frequencies(self):
        """Test eviction respects frequency differences."""
        c = LFUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        c['a']
        c['a']
        c['c'] = 3
        assert 'b' not in c
        assert 'a' in c
        assert 'c' in c
