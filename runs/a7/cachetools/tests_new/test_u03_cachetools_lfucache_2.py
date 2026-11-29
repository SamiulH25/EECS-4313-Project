from cachetools import *
from cachetools import LFUCache

def test_lfu_popitem_returns_least_frequent():
    """Test that popitem returns the item with lowest frequency."""
    c = LFUCache(maxsize=2)
    c[1] = 1
    c[2] = 2
    _ = c[1]
    _ = c[1]
    _ = c[2]
    key, value = c.popitem()
    print(f'Popped: key={key}, value={value}')
    assert key == 2, f'Expected key=2 (least frequent), got key={key}'
    assert value == 2
    assert 1 in c
