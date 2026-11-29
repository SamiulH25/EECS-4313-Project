import pytest
from hypothesis import given, strategies as st
from cachetools import _TimedCache
from datetime import timedelta

class FakeTimer:

    def __init__(self):
        self._time = 0

    def __enter__(self):
        return self._time

    def __exit__(self, *args):
        pass

    def advance(self, delta):
        self._time += delta

def make_timer():
    t = FakeTimer()
    return (t, lambda: t._time)

def make_cache(timer_func=None):
    if timer_func is None:
        return _TimedCache(maxsize=10)
    return _TimedCache(maxsize=10, timer=timer_func)

@pytest.mark.parametrize('ttl_seconds', [0, 1, 5])
def test_currsize_with_expiration(ttl_seconds):
    """Test that currsize correctly excludes expired items."""
    cache = make_cache()
    cache[1] = ('a', ttl_seconds)
    cache[2] = ('b', ttl_seconds)
    cache[3] = ('c', ttl_seconds)
    assert cache.currsize == 3
    t, _ = make_timer()
    with cache.timer as time:
        cache.expire(time + ttl_seconds + 1)
    assert cache.currsize == 0

def test_setdefault_creates_entry():
    """Test that setdefault creates entry if key is missing."""
    cache = make_cache()
    cache.setdefault('missing', 'new_value')
    assert cache['missing'] == 'new_value'
    assert cache.currsize == 1
    cache.setdefault('existing', 'other_value')
    cache['existing'] = 'original_value'
    assert cache['existing'] == 'original_value'

def test_repr_with_timer():
    """Test that __repr__ works correctly."""
    cache = make_cache()
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    repr_str = repr(cache)
    assert 'maxsize' in repr_str
    assert 'key1' in repr_str or 'key2' in repr_str

def test_timer_property():
    """Test that timer property returns the configured timer function."""
    custom_timer = lambda: 42.0
    cache = make_cache(custom_timer)
    assert cache.timer == custom_timer
    assert cache.timer() == 42.0

@given(st.lists(st.integers(), min_size=0, max_size=20))
def test_timedcache_operations_differential(values):
    """Differential test comparing _TimedCache operations against a reference model."""
    ref_values = {}
    ref_keys = []
    timed_cache = make_cache()
    for val in values:
        ref_values[val] = val
        timed_cache[val] = val
        assert val in timed_cache, f'Failed to contain {val}'
        assert val in ref_values, f'Reference failed to contain {val}'
        assert len(timed_cache) == len(ref_values), f'Length mismatch: timed={len(timed_cache)}, ref={len(ref_values)}'
        assert timed_cache.get(val) == ref_values.get(val), f'Get mismatch for {val}'
        if val in timed_cache:
            popped = timed_cache.pop(val)
            del ref_values[val]
            assert popped == ref_values.get(val, 'DELETED'), f'Pop mismatch for {val}'
    assert len(timed_cache) == len(ref_values), f'Final length mismatch: timed={len(timed_cache)}, ref={len(ref_values)}'
    for key in timed_cache:
        assert key in ref_values, f'Missing key in timed cache: {key}'
        assert timed_cache[key] == ref_values[key], f'Value mismatch for {key}: timed={timed_cache[key]}, ref={ref_values[key]}'

def test_empty_cache_operations():
    """Test operations on an empty cache."""
    cache = make_cache()
    assert cache.get('missing') is None
    assert cache.get('missing', 'default') == 'default'
    with pytest.raises(KeyError):
        cache.pop('missing')
    assert cache.pop('missing', 'default') == 'default'
    cache.setdefault('new', 'value')
    assert cache['new'] == 'value'
    assert len(cache) == 1
