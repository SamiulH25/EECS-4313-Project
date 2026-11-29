from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


class TestDefaultSizeGetItem:
    def test_getitem_returns_one(self):
        cache = _DefaultSize()
        result = cache[42]
        assert result == 1

    def test_getitem_any_key(self):
        cache = _DefaultSize()
        for key in [None, 0, -1, "a", [], {}]:
            assert cache[key] == 1


class TestDefaultSizeSetItem:
    def test_setitem_value_one(self):
        cache = _DefaultSize()
        cache[1] = 1
        assert True  # Should not raise AssertionError

    def test_setitem_value_not_one_raises(self):
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[1] = 2

    def test_setitem_zero_fails(self):
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[0] = 0

    def test_setitem_negative_fails(self):
        cache = _DefaultSize()
        with pytest.raises(AssertionError):
            cache[-5] = -1


class TestDefaultSizePop:
    def test_pop_returns_one(self):
        cache = _DefaultSize()
        result = cache.pop(42)
        assert result == 1

    def test_pop_with_default_returns_one(self):
        cache = _DefaultSize()
        result = cache.pop(None, "default")
        assert result == 1

    def test_pop_with_missing_default_returns_one(self):
        cache = _DefaultSize()
        result = cache.pop("missing", None)
        assert result == 1


class TestDefaultSizeConsistency:
    @given(st.integers(-100, 100))
    def test_getset_consistency(self, key):
        cache = _DefaultSize()
        cache[key] = 1
        val = cache[key]
        assert val == 1

    @given(st.integers(-100, 100))
    def test_pop_after_get(self, key):
        cache = _DefaultSize()
        cache[key] = 1
        val = cache.pop(key)
        assert val == 1


class TestDefaultSizeMultipleKeys:
    @given(st.lists(st.integers(), min_size=1, max_size=10))
    def test_multiple_keys(self, keys):
        cache = _DefaultSize()
        for k in keys:
            cache[k] = 1
            assert cache[k] == 1
        for k in keys:
            v = cache.pop(k)
            assert v == 1


class TestDefaultSizeMixedTypes:
    @given(st.sampled_from([
        st.integers(),
        st.text(),
        st.booleans(),
        st.lists(st.integers()),
        st.dictionaries(st.text(), st.integers())
    ]))
    def test_mixed_types_as_key(self, key):
        cache = _DefaultSize()
        cache[key] = 1
        assert cache[key] == 1
        v = cache.pop(key)
        assert v == 1


class TestDefaultSizeBoundaryValues:
    def test_boundary_zero(self):
        cache = _DefaultSize()
        cache[0] = 1
        assert cache[0] == 1
        assert cache.pop(0) == 1

    def test_boundary_negative(self):
        cache = _DefaultSize()
        cache[-1] = 1
        assert cache[-1] == 1
        assert cache.pop(-1) == 1

    def test_boundary_empty_string(self):
        cache = _DefaultSize()
        cache[""] = 1
        assert cache[""] == 1
        assert cache.pop("") == 1


class TestDefaultSizeModelBased:
    @given(st.integers(-1000, 1000))
    def test_model_based_single(self, key):
        model = {}
        cache = _DefaultSize()
        
        cache[key] = 1
        assert cache[key] == 1
        
        val = cache.pop(key)
        assert val == 1
    
    @given(st.lists(st.integers(), min_size=1, max_size=30))
    def test_model_based_sequence(self, keys):
        model = {}
        cache = _DefaultSize()
        
        for k in keys:
            cache[k] = 1
            assert cache[k] == 1
        
        for k in keys:
            val = cache.pop(k)
            assert val == 1


class TestDefaultSizeCrossMethod:
    def test_set_then_get_then_pop(self):
        cache = _DefaultSize()
        cache[42] = 1
        assert cache[42] == 1
        assert cache.pop(42) == 1


class TestDefaultSizeLargeInput:
    def test_many_operations(self):
        cache = _DefaultSize()
        for i in range(1000):
            cache[i] = 1
            assert cache[i] == 1
            cache.pop(i)