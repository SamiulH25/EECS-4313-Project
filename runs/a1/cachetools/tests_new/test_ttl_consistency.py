import pytest
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0):
        self.t = start

    def __call__(self):
        return self.t

def test_contains_vs_getitem_at_exact_expiry():
    """Test that __contains__ and __getitem__ agree at exact expiry boundary."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=10, timer=timer)
    cache[1] = 'value1'
    timer.t = 10
    assert 1 not in cache, f'__contains__ should return False at exact expiry, got {1 in cache}'
    with pytest.raises(KeyError):
        cache[1]
