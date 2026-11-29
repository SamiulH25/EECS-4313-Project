import random
from hypothesis import given, strategies as st
from sortedcontainers import SortedKeyList

def test_irange_inclusive_exclusive_boundaries():
    """Test inclusive/exclusive boundaries work correctly."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    result = list(skl.irange(minimum=2, maximum=4))
    assert result == [2, 3, 4]
    result = list(skl.irange(inclusive=(False, True), minimum=2, maximum=4))
    assert result == [3, 4]
    result = list(skl.irange(inclusive=(True, False), minimum=2, maximum=4))
    assert result == [2, 3]
    result = list(skl.irange(inclusive=(False, False), minimum=2, maximum=4))
    assert result == []

def test_irange_with_key_function():
    """irange should work correctly with key function applied."""
    from operator import neg
    skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
    result = list(skl.irange(minimum=-2, maximum=-4))
    assert result == [4, 3, 2]
