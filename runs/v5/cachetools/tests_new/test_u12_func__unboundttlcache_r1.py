from cachetools import *
import math
from cachetools.func import _UnboundTTLCache

class FakeTimer:
    """A fake timer that returns a fixed value."""

    def __init__(self, start_time):
        self.current_time = start_time

    def __call__(self):
        return self.current_time

def test_ttl_still_works_with_unbounded_cache():
    """Test that TTL expiration still works even with unbounded cache."""
    timer = FakeTimer(0)
    cache = _UnboundTTLCache(ttl=5, timer=timer.__call__)
    cache['key'] = 'value'
    assert 'key' in cache
    timer.current_time = 4
    assert 'key' in cache
    timer.current_time = 5
    try:
        _ = cache['key']
        assert False, 'Key should have expired'
    except KeyError:
        pass
    assert 'key' not in cache
