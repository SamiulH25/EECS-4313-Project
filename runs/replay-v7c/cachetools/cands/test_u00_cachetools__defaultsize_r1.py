"""Tests for cachetools._DefaultSize.__getitem__, __setitem__, pop."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


# Reference model: a simple dict-like object with documented behavior
class RefDefaultSize(dict):
    """Reference implementation that behaves like a normal dict."""
    def pop(self, key, default=None):
        return super().pop(key, default)


def make_ref():
    return RefDefaultSize()


class TestGetItem:
    """Tests for __getitem__."""

    def test_getitem_returns_one(self):
        d = _DefaultSize()
        assert d[42] == 1

    def test_getitem_with_none_key(self):
        d = _DefaultSize()
        assert d[None] == 1

    def test_getitem_with_empty_string_key(self):
        d = _DefaultSize()
        assert d[""] == 1

    @given(st.integers(min_value=-100, max_value=100))
    def test_getitem_with_random_int_keys(self, key):
        d = _DefaultSize()
        assert d[key] == 1

    @given(st.lists(st.integers(), min_size=0, max_size=30))
    def test_getitem_with_multiple_keys(self, keys):
        d = _DefaultSize()
        for k in keys:
            assert d[k] == 1


class TestSetItem:
    """Tests for __setitem__."""

    def test_setitem_with_one(self):
        d = _DefaultSize()
        d[42] = 1  # Should not raise

    def test_setitem_with_not_one_raises(self):
        d = _DefaultSize()
        with pytest.raises(AssertionError):
            d[42] = 2

    def test_setitem_with_zero(self):
        d = _DefaultSize()
        with pytest.raises(AssertionError):
            d["x"] = 0

    def test_setitem_with_negative(self):
        d = _DefaultSize()
        with pytest.raises(AssertionError):
            d["y"] = -5

    def test_setitem_with_float(self):
        d = _DefaultSize()
        with pytest.raises(AssertionError):
            d["z"] = 1.5

    def test_setitem_with_string(self):
        d = _DefaultSize()
        with pytest.raises(AssertionError):
            d["a"] = "hello"

    @given(st.integers(min_value=-100, max_value=100), st.text())
    def test_setitem_with_random_values(self, key, value):
        d = _DefaultSize()
        if value != 1:
            with pytest.raises(AssertionError):
                d[key] = value
        else:
            d[key] = value  # Should not raise

    @given(st.lists(st.integers(), min_size=1, max_size=20))
    def test_setitem_sequence_of_operations(self, keys):
        d = _DefaultSize()
        expected = [1] * len(keys)
        for i, k in enumerate(keys):
            try:
                d[k] = 1
            except AssertionError:
                pass
            assert d[k] == 1


class TestPop:
    """Tests for pop."""

    def test_pop_returns_one(self):
        d = _DefaultSize()
        result = d.pop(42)
        assert result == 1

    def test_pop_with_default_returns_one(self):
        d = _DefaultSize()
        result = d.pop(None, "default")
        assert result == 1

    def test_pop_with_none_default_returns_one(self):
        d = _DefaultSize()
        result = d.pop("key", None)
        assert result == 1

    def test_pop_with_integer_default_returns_one(self):
        d = _DefaultSize()
        result = d.pop("key", 999)
        assert result == 1

    @given(st.integers(min_value=-100, max_value=100))
    def test_pop_with_random_key_and_defaults(self, key):
        d = _DefaultSize()
        result = d.pop(key, "any_default")
        assert result == 1


class TestCrossMethodConsistency:
    """Metamorphic tests checking consistency between methods."""

    def test_setitem_then_getitem_agrees(self):
        d = _DefaultSize()
        d[42] = 1
        assert d[42] == 1

    def test_setitem_with_wrong_value_doesnt_affect_getitem(self):
        d = _DefaultSize()
        try:
            d[42] = 2
        except AssertionError:
            pass
        assert d[42] == 1

    def test_pop_returns_same_as_getitem(self):
        d = _DefaultSize()
        key = 42
        val_get = d[key]
        val_pop = d.pop(key)
        assert val_get == val_pop

    def test_pop_with_default_returns_same_as_getitem(self):
        d = _DefaultSize()
        key = 42
        val_get = d[key]
        val_pop = d.pop(key, "default")
        assert val_get == val_pop

    @given(st.integers(min_value=-10, max_value=10))
    def test_pop_with_various_keys_and_defaults(self, key):
        d = _DefaultSize()
        val_get = d[key]
        val_pop = d.pop(key, "default_val")
        assert val_get == val_pop

    @given(st.lists(st.integers(), min_size=1, max_size=20))
    def test_pop_sequence_restores_state(self, keys):
        d = _DefaultSize()
        initial = {k: d[k] for k in keys}
        for k in keys:
            d.pop(k, "default")
        # After pops, getitem should still return 1
        for k in keys:
            assert d[k] == 1


class TestDifferentialVsReference:
    """Differential tests comparing against reference model."""

    def test_getitem_vs_reference(self):
        d = _DefaultSize()
        ref = make_ref()
        for key in [42, None, "", "test"]:
            assert d[key] == ref[key]

    def test_setitem_vs_reference(self):
        d = _DefaultSize()
        ref = make_ref()
        for key in [42, None, "a", "b"]:
            d[key] = 1
            ref[key] = 1
            assert d[key] == ref[key]

    def test_pop_vs_reference(self):
        d = _DefaultSize()
        ref = make_ref()
        for key in [42, None, "a", "b"]:
            d[key] = 1
            ref[key] = 1
            assert d.pop(key) == ref.pop(key)

    @given(st.lists(st.integers(), min_size=1, max_size=20))
    def test_random_sequence_vs_reference(self, keys):
        d = _DefaultSize()
        ref = make_ref()
        for k in keys:
            d[k] = 1
            ref[k] = 1
            assert d[k] == ref[k]
            val_d = d.pop(k, "default")
            val_r = ref.pop(k, "default")
            assert val_d == val_r
            assert d[k] == ref[k]


class TestBoundaryValues:
    """Tests at boundary conditions."""

    def test_pop_with_no_args(self):
        d = _DefaultSize()
        result = d.pop()
        assert result == 1

    def test_pop_with_none_arg(self):
        d = _DefaultSize()
        result = d.pop(None)
        assert result == 1

    def test_pop_with_very_long_key(self):
        d = _DefaultSize()
        long_key = "x" * 1000
        result = d.pop(long_key)
        assert result == 1

    def test_pop_with_unicode_key(self):
        d = _DefaultSize()
        unicode_key = "日本語テスト"
        result = d.pop(unicode_key)
        assert result == 1

    def test_pop_with_boolean_key(self):
        d = _DefaultSize()
        result = d.pop(True)
        assert result == 1

    def test_pop_with_list_key(self):
        d = _DefaultSize()
        result = d.pop([1, 2, 3])
        assert result == 1