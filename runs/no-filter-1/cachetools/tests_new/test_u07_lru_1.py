from cachetools import _TimedCache
from cachetools import *
import cachetools
import random

def test_lru_contains_vs_getitem_boundary():
    """Test that __contains__ and __getitem__ agree on LRU boundary.
    
    The bug is that __contains__ uses < while __getitem__ uses <=,
    causing them to disagree at the exact boundary.
    """
    cache = cachetools.LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    _ = cache['a']
    cache2 = cachetools.LRUCache(maxsize=3)
    cache2['a'] = 1
    cache2['b'] = 2
    cache2['c'] = 3
    assert 'a' in cache2
    assert 'b' in cache2
    assert 'c' in cache2
    _ = cache2['a']
    cache2['d'] = 4
    contains_a = 'a' in cache2
    contains_b = 'b' in cache2
    contains_c = 'c' in cache2
    contains_d = 'd' in cache2
    try:
        _ = cache2['a']
        getitem_a = True
    except KeyError:
        getitem_a = False
    try:
        _ = cache2['b']
        getitem_b = True
    except KeyError:
        getitem_b = False
    try:
        _ = cache2['c']
        getitem_c = True
    except KeyError:
        getitem_c = False
    try:
        _ = cache2['d']
        getitem_d = True
    except KeyError:
        getitem_d = False
    assert contains_a == getitem_a, f"'a': __contains__={contains_a}, __getitem__={getitem_a}"
    assert contains_b == getitem_b, f"'b': __contains__={contains_b}, __getitem__={getitem_b}"
    assert contains_c == getitem_c, f"'c': __contains__={contains_c}, __getitem__={getitem_c}"
    assert contains_d == getitem_d, f"'d': __contains__={contains_d}, __getitem__={getitem_d}"

def test_lru_size_boundary():
    """Test that cache size is correct at boundary."""
    cache = cachetools.LRUCache(maxsize=2)
    cache['a'] = 1
    cache['b'] = 2
    cache['c'] = 3
    assert len(cache) == 2, f'Expected 2 items, got {len(cache)}'
    keys = set(cache.keys())
    assert len(keys) == 2
    assert 'a' in keys
    assert 'c' in keys
    assert 'b' not in keys
