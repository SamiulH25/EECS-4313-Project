from cachetools import *
from cachetools import LFUCache

def test_lfu_access_increments_counter():
    """Test that accessing an item increments its counter."""
    c = LFUCache(maxsize=3)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    _ = c['a']
    _ = c['a']
    key, val = c.popitem()
    assert key != 'a', 'Most accessed item should not be evicted first'

def test_lfu_setitem_then_access():
    """Test setitem followed by access."""
    c = LFUCache(maxsize=2)
    c['a'] = 1
    _ = c['a']
    c['b'] = 2
    key, val = c.popitem()
    assert key == 'b', f"Expected 'b' but got '{key}'"

def test_lfu_multiple_accesses():
    """Test that multiple accesses increase frequency."""
    c = LFUCache(maxsize=3)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    for _ in range(5):
        _ = c['a']
    _ = c['b']
    key, val = c.popitem()
    assert key == 'c', f"Expected 'c' but got '{key}'"

def test_lfu_larger_cache():
    """Test LFU with larger cache."""
    c = LFUCache(maxsize=5)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    c['d'] = 4
    c['e'] = 5
    for _ in range(3):
        _ = c['a']
    for _ in range(2):
        _ = c['b']
    for _ in range(1):
        _ = c['c']
    key, val = c.popitem()
    assert key in ('d', 'e'), f"Expected 'd' or 'e' but got '{key}'"
