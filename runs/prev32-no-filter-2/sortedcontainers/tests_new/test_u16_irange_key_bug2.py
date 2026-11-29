from sortedcontainers import SortedList
from sortedcontainers import *
import sortedcontainers

def test_irange_key_inclusive_false_max_boundary_with_key():
    """Test irange_key with inclusive=(False, False) when max_key is at boundary with key function."""
    s = sortedcontainers.SortedList([1, 2, 3, 4, 5], key=lambda x: x * 2)
    result = list(s.irange_key(0, 10, inclusive=(False, False)))
    expected = []
    assert result == expected, f'Expected {expected}, got {result}'
