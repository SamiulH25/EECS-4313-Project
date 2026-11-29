from sortedcontainers import *
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList

class TestSortedList_DelItem_Slice:
    """Tests for __delitem__ with slicing operations."""

    def test_delete_suffix_slice(self):
        sl = SortedList('abcde')
        del sl[3:]
        assert list(sl) == ['a', 'b', 'c']
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
