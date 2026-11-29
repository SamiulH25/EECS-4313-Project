from cachetools import *
from cachetools import TTLCache
import time

def test_contains_vs_getitem_at_boundary():
    """Test that __contains__ and __getitem__ agree at the exact TTL boundary."""
    timer = [0]

    def my_timer():
        return timer[0]
    cache = TTLCache(maxsize=10, ttl=10, timer=my_timer)
    cache['key'] = 'value'
    timer[0] = 10
    contains = 'key' in cache
    try:
        value = cache['key']
        getitem_ok = True
    except KeyError:
        getitem_ok = False
    assert contains == getitem_ok, f'At exactly ttl=10: contains={contains}, getitem_ok={getitem_ok}'
if __name__ == '__main__':
    import pytest
    pytest.main([__file__, '-v'])
