"""Pytest tests for cachetools._TimedCache to expose injected bugs."""
import pytest
from hypothesis import given, strategies as st
from datetime import timedelta
from collections.abc import MutableMapping

class FakeTimer:
    """A fake timer that returns a monotonically increasing value."""

    def __init__(self):
        self._time = 0

    def __enter__(self):
        return self._time

    def __exit__(self, *args):
        pass

    @property
    def time(self):
        return self._time

    def advance(self, delta):
        self._time += delta

def make_timed_cache(timer_func=None):
    from cachetools import _TimedCache
    if timer_func is None:
        timer_func = lambda: FakeTimer()
    return _TimedCache(maxsize=3, timer=timer_func)

@given(st.lists(st.tuples(st.text(), st.integers()), min_size=0, max_size=10))
def test_timedcache_with_custom_values(items):
    """Test with various key-value pairs including strings and negative numbers."""
    from cachetools import _TimedCache
    ref_cache = dict()
    timed_cache = _TimedCache(maxsize=5, timer=lambda: FakeTimer())
    for key, val in items:
        timed_cache[key] = val
        ref_cache[key] = val
    for key in list(timed_cache.keys()):
        assert timed_cache[key] == ref_cache[key]
    for key in list(ref_cache.keys()):
        assert key in timed_cache
        assert timed_cache.pop(key) == ref_cache.pop(key)
    assert len(timed_cache) == len(ref_cache)
    assert set(timed_cache.keys()) == set(ref_cache.keys())
