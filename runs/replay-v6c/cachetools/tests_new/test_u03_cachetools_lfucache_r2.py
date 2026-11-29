from cachetools import *
import pytest
from hypothesis import given, strategies as st
from collections import Counter
from cachetools import LFUCache

class TestLFUPopItemLeastFrequent:
    """Test that popitem returns the least frequently used item."""

    def test_popitem_returns_least_frequent(self):
        cache = LFUCache(maxsize=3)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']
        result = cache.popitem()
        assert result[0] == 'b'
