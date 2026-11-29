from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_index_with_start_and_stop():
    """Test index with start and stop parameters."""
    sl = SortedKeyList(key=lambda x: x)
    sl.add(1)
    sl.add(2)
    sl.add(3)
    sl.add(4)
    assert sl.index(3, 0, 3) == 2
    try:
        sl.index(3, 0, 2)
        assert False, 'Should have raised ValueError'
    except ValueError:
        pass
