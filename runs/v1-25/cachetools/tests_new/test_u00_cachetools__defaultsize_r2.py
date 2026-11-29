import pytest
from cachetools import _DefaultSize

def ref_pop(d, key):
    if key not in d:
        raise KeyError(key)
    val = d.pop(key)
    return val

def ref_set_get(d, key, value):
    d[key] = value
    return d[key]

class TestPopBehavior:

    def test_pop_many_items(self):
        """Pop should work correctly after multiple set operations."""
        cache = _DefaultSize()
        cache[1] = 100
        cache[2] = 200
        cache[3] = 300
        assert cache.pop(1) == 100
        assert cache.pop(2) == 200
        assert cache.pop(3) == 300
        assert len(cache) == 0
