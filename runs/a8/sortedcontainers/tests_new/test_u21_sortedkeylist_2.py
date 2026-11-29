from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_index_stop_boundary():
    """Test index with stop at boundary."""
    sl = SortedKeyList(key=lambda x: x)
    sl.add(1)
    sl.add(2)
    sl.add(3)
    sl.add(4)
    sl.add(5)
    idx = sl.index(3, stop=3)
    assert idx == 2, f'Expected index 2, got {idx}'
    try:
        idx = sl.index(3, stop=2)
        assert False, f'Expected ValueError, got index {idx}'
    except ValueError:
        pass
