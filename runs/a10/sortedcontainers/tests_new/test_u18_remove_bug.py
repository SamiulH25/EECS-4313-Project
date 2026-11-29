from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_remove_with_duplicate_keys():
    """Test remove when multiple values have the same key."""
    skl = SortedKeyList([2, 4, 1, 3, 6, 8], key=lambda x: x % 2)
    assert len(skl) == 6
    skl.remove(2)
    assert 2 not in skl
    assert 4 in skl
    assert 6 in skl
    assert 8 in skl
