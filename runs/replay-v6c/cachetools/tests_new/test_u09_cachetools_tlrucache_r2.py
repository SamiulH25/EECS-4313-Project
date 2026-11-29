"""Test TLRUCache with focus on untested branches and risk points."""
from cachetools import *
import math
from collections import OrderedDict
from hypothesis import given, strategies as st
import pytest
from cachetools import TLRUCache

class FakeTimer:
    """Fake timer for testing without real time dependencies."""

    def __init__(self, start=0):
        self._time = start

    def __call__(self):
        return self._time

    def tick(self):
        self._time += 1

class SimpleTtu:
    """Simple time-to-use function that returns a fixed offset."""

    def __init__(self, offset):
        self.offset = offset

    def __call__(self, key, value, now):
        return now + self.offset

class AlwaysImmediateTtu:
    """TTU that expires immediately (offset=0)."""

    def __call__(self, key, value, now):
        return now

class NeverExpiresTtu:
    """TTU that never expires (returns infinity)."""

    @staticmethod
    def __call__(key, value, now):
        return math.inf

def test_getitem_returns_missing_for_expired_item():
    """Test that __getitem__ returns missing for expired items."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    with pytest.raises(KeyError):
        _ = cache['a']

def test_delitem_raises_keyerror_for_expired_item():
    """Test that __delitem__ raises KeyError for expired items."""
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=FakeTimer(0))
    cache['a'] = 1
    with pytest.raises(KeyError):
        del cache['a']

@given(st.lists(st.integers(min_value=0, max_value=5), min_size=0, max_size=5))
def test_differential_contains_vs_getitem_boundary(data):
    """Differential test checking consistency between __contains__ and __getitem__."""
    fake_timer = FakeTimer(start=0)
    cache = TLRUCache(maxsize=5, ttu=AlwaysImmediateTtu(), timer=fake_timer)
    ref_dict = {}
    operations = [('set', 0, 10), ('set', 1, 20), ('set', 2, 30), ('get', 0), ('get', 1), ('get', 2), ('set', 3, 40), ('set', 4, 50), ('get', 0), ('get', 1), ('get', 2), ('get', 3), ('get', 4)]
    for op in operations:
        if op[0] == 'set':
            k, v = (op[1], op[2])
            cache[k] = v
            ref_dict[k] = v
        elif op[0] == 'get':
            k = op[1]
            if k in cache:
                _ = cache[k]
            if k in ref_dict:
                _ = ref_dict[k]
    for k in range(5):
        contains_result = k in cache
        try:
            get_result = cache[k]
            reachable = True
        except KeyError:
            reachable = False
        assert contains_result == reachable, f'Key {k}: contains={contains_result}, get_reachable={reachable}'
