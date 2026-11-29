"""Tests for cachetools._DefaultSize.__getitem__, __setitem__, pop."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


class TestDefaultSizeGetItem:
    """Test __getitem__ returns 1 for any key."""

    def test_getitem_returns_one(self):
        ds = _DefaultSize()
        assert ds["any_key"] == 1

    def test_getitem_different_keys(self):
        ds = _DefaultSize()
        assert ds["a"] == 1
        assert ds["b"] == 1
        assert ds[0] == 1
        assert ds[-1] == 1

    def test_getitem_after_setitem(self):
        ds = _DefaultSize()
        ds["key"] = 5
        # Should still return 1 regardless of what was set
        assert ds["key"] == 1


class TestDefaultSizeSetItem:
    """Test __setitem__ only accepts value == 1 and raises for others."""

    def test_setitem_with_one_succeeds(self):
        ds = _DefaultSize()
        ds["key"] = 1
        # If no exception raised, it's considered success

    def test_setitem_with_not_one_raises(self):
        ds = _DefaultSize()
        with pytest.raises(AssertionError):
            ds["key"] = 2

    def test_setitem_zero_raises(self):
        ds = _DefaultSize()
        with pytest.raises(AssertionError):
            ds["key"] = 0

    def test_setitem_negative_raises(self):
        ds = _DefaultSize()
        with pytest.raises(AssertionError):
            ds["key"] = -1

    def test_setitem_float_raises(self):
        ds = _DefaultSize()
        with pytest.raises(AssertionError):
            ds["key"] = 1.0

    def test_setitem_string_raises(self):
        ds = _DefaultSize()
        with pytest.raises(AssertionError):
            ds["key"] = "one"

    def test_setitem_none_raises(self):
        ds = _DefaultSize()
        with pytest.raises(AssertionError):
            ds["key"] = None


class TestDefaultSizePop:
    """Test pop always returns 1."""

    def test_pop_returns_one(self):
        ds = _DefaultSize()
        assert ds.pop("any_key") == 1

    def test_pop_different_keys(self):
        ds = _DefaultSize()
        assert ds.pop("a") == 1
        assert ds.pop("b") == 1

    def test_pop_empty_dict(self):
        ds = _DefaultSize()
        assert ds.pop(None) == 1


class TestDefaultSizeCrossMethodConsistency:
    """Test that operations are consistent across methods."""

    def test_setitem_then_getitem_boundary(self):
        ds = _DefaultSize()
        ds["key"] = 1
        # After setting to 1, get should return 1
        assert ds["key"] == 1

    def test_setitem_then_getitem_wrong_value(self):
        ds = _DefaultSize()
        ds["key"] = 999
        # Even after setting to 999, get should return 1
        assert ds["key"] == 1

    def test_multiple_setitems_all_return_one_on_get(self):
        ds = _DefaultSize()
        ds["a"] = 1
        ds["b"] = 1
        ds["c"] = 1
        assert ds["a"] == 1
        assert ds["b"] == 1
        assert ds["c"] == 1


class TestDefaultSizeModelBased:
    """Model-based tests comparing against a reference implementation."""

    @given(st.integers(-100, 100), st.integers(-100, 100))
    def test_getitem_consistency_random_keys(self, k1, k2):
        ds = _DefaultSize()
        ref = {}
        for _ in range(10):
            ds[k1] = 1
            ref[k1] = 1
            assert ds[k1] == 1
            assert ds[k2] == 1
            assert ref[k2] == 1

    @given(st.lists(st.integers(-50, 50), min_size=0, max_size=30))
    def test_setitem_sequence_consistency(self, keys):
        ds = _DefaultSize()
        for k in keys:
            try:
                ds[k] = 1
            except AssertionError:
                pass
            assert ds[k] == 1

    @given(st.lists(st.integers(-50, 50), min_size=0, max_size=30))
    def test_pop_sequence_consistency(self, keys):
        ds = _DefaultSize()
        for k in keys:
            result = ds.pop(k)
            assert result == 1


class TestDefaultSizeBoundaryValues:
    """Test boundary values and edge cases."""

    def test_getitem_empty_string_key(self):
        ds = _DefaultSize()
        assert ds[""] == 1

    def test_getitem_unicode_key(self):
        ds = _DefaultSize()
        assert ds["unicode_🔑_key"] == 1

    def test_getitem_tuple_key(self):
        ds = _DefaultSize()
        assert ds[(1, 2)] == 1

    def test_getitem_list_key(self):
        ds = _DefaultSize()
        assert ds[[1, 2]] == 1

    def test_setitem_boolean_true(self):
        ds = _DefaultSize()
        ds[True] = 1
        assert ds[True] == 1

    def test_setitem_boolean_false(self):
        ds = _DefaultSize()
        ds[False] = 1
        assert ds[False] == 1

    def test_pop_boolean_true(self):
        ds = _DefaultSize()
        assert ds.pop(True) == 1

    def test_pop_boolean_false(self):
        ds = _DefaultSize()
        assert ds.pop(False) == 1

    def test_pop_large_integer(self):
        ds = _DefaultSize()
        assert ds.pop(999999999999) == 1

    def test_pop_negative_integer(self):
        ds = _DefaultSize()
        assert ds.pop(-999999999999) == 1

    def test_setitem_float_one(self):
        ds = _DefaultSize()
        ds[1.0] = 1
        assert ds[1.0] == 1

    def test_setitem_float_not_one(self):
        ds = _DefaultSize()
        ds[1.0] = 1.5
        assert ds[1.0] == 1
