import pytest
from cachetools import TTLCache

class FakeTimer:

    def __init__(self, start=0):
        self.t = start

    def __call__(self):
        return self.t

def test_getitem_at_exact_expiry():
    """Test __getitem__ at exact expiry - should raise KeyError."""
    timer = FakeTimer(0)
    cache = TTLCache(maxsize=10, ttl=10, timer=timer)
    cache[1] = 'value1'
    timer.t = 10
    with pytest.raises(KeyError):
        cache[1]
