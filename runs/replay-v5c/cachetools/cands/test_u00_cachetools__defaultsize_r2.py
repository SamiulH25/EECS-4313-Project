"""Tests for cachetools._DefaultSize focusing on risk points."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


class TestDefaultSizeRiskPoints:
    """Target the suspicious lines in _DefaultSize.__setitem__, __getitem__, pop."""

    def test_setitem_with_one_succeeds(self):
        """Line 35: value == 1 should allow setting to 1."""
        cache = _DefaultSize()
        cache[1] = 1
        assert cache[1] == 1

    def test_setitem_with_not_one_raises(self):
        """Line 35: value != 1 should raise AssertionError."""
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[1] = 2

    def test_setitem_zero_raises(self):
        """Boundary: zero should not be allowed."""
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[0] = 0

    def test_setitem_negative_raises(self):
        """Boundary: negative values should not be allowed."""
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[-1] = -1

    def test_getitem_returns_one(self):
        """Line 32: __getitem__ should always return 1."""
        cache = _DefaultSize()
        assert cache["any_key"] == 1

    def test_pop_returns_one(self):
        """Line 38: pop should return 1."""
        cache = _DefaultSize()
        result = cache.pop("some_key")
        assert result == 1

    def test_multiple_setitems_all_return_one_on_get(self):
        """Consistency: after multiple setitems, all keys return 1."""
        cache = _DefaultSize()
        cache[1] = 1
        cache[2] = 1
        cache[3] = 1
        assert cache[1] == 1
        assert cache[2] == 1
        assert cache[3] == 1

    def test_setitem_boolean_true_succeeds(self):
        """Boolean True == 1 in Python, should succeed."""
        cache = _DefaultSize()
        cache[True] = True
        assert cache[True] == 1

    def test_setitem_boolean_false_raises(self):
        """Boolean False != 1, should raise."""
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[False] = False

    def test_float_one_succeeds(self):
        """Float 1.0 == 1, should succeed."""
        cache = _DefaultSize()
        cache[1.0] = 1.0
        assert cache[1.0] == 1

    @given(keys=st.lists(st.integers(), min_size=1, max_size=10))
    def test_random_setitem_sequence_consistency(self, keys):
        """Model-based: random sequence of setitems followed by gets."""
        cache = _DefaultSize()
        expected_values = {k: 1 for k in keys}
        for k in keys:
            try:
                cache[k] = 1
            except AssertionError:
                pass
        for k in keys:
            if k in expected_values:
                assert cache[k] == 1

    @given(keys=st.lists(st.integers(), min_size=1, max_size=10), values=st.lists(st.integers(), min_size=1, max_size=10))
    def test_random_setitem_pop_consistency(self, keys, values):
        """Metamorphic: set and then pop returns 1 regardless of key."""
        cache = _DefaultSize()
        for i, (k, v) in enumerate(zip(keys, values)):
            try:
                cache[k] = v
            except AssertionError:
                pass
        popped = cache.pop(keys[i])
        assert popped == 1
