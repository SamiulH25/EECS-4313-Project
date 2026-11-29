from cachetools import *
import pytest
from cachetools import LFUCache

class TestPopitemLeastFrequentlyUsed:
    """Test popitem returns least frequently used item."""

    def test_popitem_returns_least_used_of_two(self):
        """When two items have different counts, least used should be evicted."""
        cache = LFUCache(maxsize=2)
        cache['a'] = 1
        cache['b'] = 2
        cache['a']
        key, value = cache.popitem()
        assert key == 'b'
        assert value == 2
