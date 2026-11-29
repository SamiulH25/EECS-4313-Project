from sortedcontainers import *
import pytest
from sortedcontainers import SortedList

class TestCrossMethodConsistency:
    """Tests cross-method consistency at boundaries."""

    def test_contains_and_getitem_after_delete(self):
        """Test that contains and getitem agree after deletion."""
        sl = SortedList([1, 2, 3, 4, 5])
        del sl[2]
        for i in range(len(sl)):
            val = sl[i]
            assert val in sl
            assert sl.index(val) == i

    def test_delete_then_contains(self):
        """Test that contains works correctly after deletion."""
        sl = SortedList([1, 2, 3, 4, 5])
        del sl[2]
        assert 3 not in sl
        for i in range(len(sl)):
            assert sl[i] in sl
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
