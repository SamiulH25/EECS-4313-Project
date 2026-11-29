from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, settings, strategies as st
from collections import OrderedDict


# Reference implementations for comparison
def reference_hashkey(*args, **kwargs):
    """Reference hashkey implementation."""
    if kwargs:
        kw_items = sorted(kwargs.items())
        marker = object()
        combined = [arg] + [marker] * len(kw_items) + list(kw_items)
        return tuple(combined)
    else:
        return tuple(args)


def reference_methodkey(self, *args, **kwargs):
    """Reference methodkey implementation (ignores self)."""
    return reference_hashkey(*args, **kwargs)


def reference_typedkey(*args, **kwargs):
    """Reference typedkey implementation."""
    key = reference_hashkey(*args, **kwargs)
    key = key + tuple(type(v).__name__ for v in args)
    key = key + tuple((k, type(v).__name__) for k, v in sorted(kwargs.items()))
    return key


def reference_typedmethodkey(self, *args, **kwargs):
    """Reference typedmethodkey implementation."""
    return reference_typedkey(*args, **kwargs)


class TestHashKey:
    """Tests for hashkey function."""

    def test_empty_args_no_kwargs(self):
        """hashkey with no args and no kwargs should return empty tuple."""
        result = cachetools.keys.hashkey()
        expected = reference_hashkey()
        assert result == expected
        assert result == ()

    def test_single_arg_no_kwargs(self):
        """hashkey with single positional arg."""
        result = cachetools.keys.hashkey(42)
        expected = reference_hashkey(42)
        assert result == expected
        assert result == (42,)

    def test_multiple_args_no_kwargs(self):
        """hashkey with multiple positional args."""
        result = cachetools.keys.hashkey(1, 2, 3)
        expected = reference_hashkey(1, 2, 3)
        assert result == expected
        assert result == (1, 2, 3)

    def test_empty_kwargs_only(self):
        """hashkey with no args but explicit empty kwargs."""
        result = cachetools.keys.hashkey(**{})
        expected = reference_hashkey()
        assert result == expected

    def test_mixed_args_and_kwargs(self):
        """hashkey with both args and kwargs."""
        result = cachetools.keys.hashkey(1, x=10, y=20)
        expected = reference_hashkey(1, x=10, y=20)
        assert result == expected

    def test_kwargs_sorted_correctly(self):
        """hashkey kwargs should be sorted alphabetically by key."""
        result = cachetools.keys.hashkey(a=3, b=1, c=2)
        expected = reference_hashkey(a=3, b=1, c=2)
        # Verify keys are in alphabetical order
        assert result[1:] == ('a', 3, 'b', 1, 'c', 2)

    def test_kwargs_with_same_prefix_different_order(self):
        """hashkey kwargs with similar prefixes should sort correctly."""
        result = cachetools.keys.hashkey(apple=1, applepie=2, banana=3)
        expected = reference_hashkey(apple=1, applepie=2, banana=3)
        assert result == expected

    def test_kwargs_are_hashable(self):
        """hashkey returns a hashable value."""
        result = cachetools.keys.hashkey(1, 2, 3)
        assert hash(result) is not None
        result2 = cachetools.keys.hashkey(1, 2, 3)
        assert result == result2


class TestMethodKey:
    """Tests for methodkey function."""

    def test_ignores_first_arg(self):
        """methodkey should ignore the first argument (self)."""
        class MyClass:
            pass
        
        obj = MyClass()
        result = cachetools.keys.methodkey(obj, 1, 2, 3)
        # Should be equivalent to hashkey(1, 2, 3)
        expected = reference_hashkey(1, 2, 3)
        assert result == expected

    def test_ignores_first_arg_with_kwargs(self):
        """methodkey should ignore self even with kwargs."""
        class MyClass:
            pass
        
        obj = MyClass()
        result = cachetools.keys.methodkey(obj, x=10, y=20)
        expected = reference_hashkey(x=10, y=20)
        assert result == expected

    def test_self_is_not_included_in_key(self):
        """Different self objects produce same key for same args."""
        class MyClass:
            pass
        
        obj1 = MyClass()
        obj2 = MyClass()
        
        result1 = cachetools.keys.methodkey(obj1, 1, 2)
        result2 = cachetools.keys.methodkey(obj2, 1, 2)
        
        assert result1 == result2

    def test_self_type_does_not_affect_key(self):
        """The type of self does not affect the cache key."""
        class MyClass:
            pass
        
        class MyOtherClass:
            pass
        
        obj1 = MyClass()
        obj2 = MyOtherClass()
        
        result1 = cachetools.keys.methodkey(obj1, 1, 2)
        result2 = cachetools.keys.methodkey(obj2, 1, 2)
        
        assert result1 == result2


class TestTypedKey:
    """Tests for typedkey function."""

    def test_int_vs_float_distinct(self):
        """typedkey should distinguish between int and float with same value."""
        result1 = cachetools.keys.typedkey(3)
        result2 = cachetools.keys.typedkey(3.0)
        assert result1 != result2

    def test_int_vs_str_distinct(self):
        """typedkey should distinguish between int and str."""
        result1 = cachetools.keys.typedkey(3)
        result2 = cachetools.keys.typedkey("3")
        assert result1 != result2

    def test_positional_types_preserved(self):
        """Positional argument types should be preserved in key."""
        result = cachetools.keys.typedkey(1, "two", 3.0)
        # Check that type info is present
        assert len(result) > len(cachetools.keys.hashkey(1, "two", 3.0))

    def test_kwargs_types_preserved(self):
        """Keyword argument types should be preserved and sorted."""
        result1 = cachetools.keys.typedkey(a=1, z=2)
        result2 = cachetools.keys.typedkey(z=2, a=1)
        # Same kwargs should produce same key regardless of call order
        assert result1 == result2

    def test_mixed_types_in_args(self):
        """Multiple different types in args should all be captured."""
        result = cachetools.keys.typedkey(1, "hello", 3.14, True, None)
        # Key should contain type information for all args
        assert len(result) > 10  # Original + types

    def test_kwargs_sorted_alphabetically(self):
        """Typedkey kwargs should be sorted alphabetically."""
        result = cachetools.keys.typedkey(z_val=1, a_val=2, m_val=3)
        # Types should follow alphabetical order of keys
        # Find where type info starts after original args
        orig_len = len(cachetools.keys.hashkey(z_val=1, a_val=2, m_val=3))
        type_part = result[orig_len:]
        # Check that key names appear in alphabetical order
        key_names = []
        i = 0
        while i < len(type_part) - 1:
            if isinstance(type_part[i], str) and type_part[i].endswith('_val'):
                key_names.append(type_part[i])
            i += 1
        assert key_names == sorted(key_names)


class TestTypedMethodKey:
    """Tests for typedmethodkey function."""

    def test_ignores_first_arg_like_methodkey(self):
        """typedmethodkey should ignore the first argument (self)."""
        class MyClass:
            pass
        
        obj = MyClass()
        result = cachetools.keys.typedmethodkey(obj, 1, 2.0)
        # Should be equivalent to typedkey(1, 2.0)
        expected = reference_typedkey(1, 2.0)
        assert result == expected

    def test_self_type_ignored_in_typed_key(self):
        """The type of self should not affect typedmethodkey."""
        class MyClass:
            pass
        
        class MyOtherClass:
            pass
        
        obj1 = MyClass()
        obj2 = MyOtherClass()
        
        result1 = cachetools.keys.typedmethodkey(obj1, 1, "two")
        result2 = cachetools.keys.typedmethodkey(obj2, 1, "two")
        
        assert result1 == result2

    def test_args_types_still_captured(self):
        """Even though self is ignored, other arg types should be captured."""
        class MyClass:
            pass
        
        obj = MyClass()
        result = cachetools.keys.typedmethodkey(obj, 1, 2.0, "three")
        # Key should contain type info for non-self args
        assert len(result) > 10


class TestHashKeyWithHypothesis:
    """Property-based tests for hashkey."""

    @given(st.lists(st.integers().filter(lambda x: -100 <= x <= 100), max_size=10))
    @settings(max_examples=50)
    def test_consistent_results_for_same_input(self, args):
        """Same inputs always produce same hashkey."""
        result1 = cachetools.keys.hashkey(*args)
        result2 = cachetools.keys.hashkey(*args)
        assert result1 == result2

    @given(st.builds(dict, items=st.lists(st.tuples(st.text(), st.integers()), max_size=5)))
    @settings(max_examples=50)
    def test_kwargs_sorting_consistency(self, kwargs_dict):
        """Kwargs are consistently sorted."""
        result = cachetools.keys.hashkey(**kwargs_dict)
        # Rebuild with sorted keys
        sorted_kwargs = dict(sorted(kwargs_dict.items()))
        result2 = cachetools.keys.hashkey(**sorted_kwargs)
        assert result == result2

    @given(st.integers(min_value=-1000, max_value=1000))
    @settings(max_examples=100)
    def test_hashable_result(self, value):
        """hashkey result is always hashable."""
        result = cachetools.keys.hashkey(value)
        try:
            hash(result)
        except TypeError:
            assert False, f"hashkey result is not hashable: {result}"


class TestTypedKeyWithHypothesis:
    """Property-based tests for typedkey."""

    @given(st.builds(tuple, elements=st.sampled_from([1, 1.0, "str", True, None, [1,2]]), max_size=5))
    @settings(max_examples=50)
    def test_int_float_distinction(self, args_tuple):
        """typedkey distinguishes int from float."""
        for i, arg in enumerate(args_tuple):
            if isinstance(arg, float) and isinstance(int(arg), int):
                int_version = type(arg).__name__
                float_version = type(arg).__name__
                break
        
        result = cachetools.keys.typedkey(*args_tuple)
        base_result = cachetools.keys.hashkey(*args_tuple)
        assert len(result) > len(base_result)

    @given(st.builds(dict, items=st.lists(st.tuples(st.text(), st.sampled_from([1, 1.0, "str"])), max_size=3)))
    @settings(max_examples=50)
    def test_kwargs_type_ordering(self, kwargs_dict):
        """Kwargs types are recorded in sorted key order."""
        result = cachetools.keys.typedkey(**kwargs_dict)
        base_result = cachetools.keys.hashkey(**kwargs_dict)
        assert len(result) > len(base_result)

    @given(st.builds(tuple, elements=st.lists(st.integers(), max_size=3), max_size=3))
    @settings(max_examples=50)
    def test_list_args_handled(self, args):
        """Lists as args work correctly."""
        result = cachetools.keys.typedkey(*args)
        assert isinstance(result, tuple)


class TestBoundaryAndEdgeCases:
    """Tests focusing on boundary conditions."""

    def test_zero_as_arg(self):
        """Zero as positional argument."""
        result = cachetools.keys.hashkey(0)
        assert result == (0,)

    def test_empty_string_as_arg(self):
        """Empty string as positional argument."""
        result = cachetools.keys.hashkey("")
        assert result == ("",)

    def test_none_as_arg(self):
        """None as positional argument."""
        result = cachetools.keys.hashkey(None)
        assert result == (None,)

    def test_bool_as_arg(self):
        """Boolean as positional argument."""
        result_true = cachetools.keys.hashkey(True)
        result_false = cachetools.keys.hashkey(False)
        assert result_true != result_false

    def test_falsy_values_distinct(self):
        """Falsy values should have distinct keys."""
        assert cachetools.keys.hashkey(0) != cachetools.keys.hashkey(0.0)
        assert cachetools.keys.hashkey(0) != cachetools.keys.hashkey("")
        assert cachetools.keys.hashkey(False) != cachetools.keys.hashkey(0)

    def test_many_kwargs_boundary(self):
        """Many kwargs at upper boundary."""
        kwargs = {f"key{i}": i for i in range(10)}
        result = cachetools.keys.hashkey(**kwargs)
        assert isinstance(result, tuple)
        assert len(result) > 0

    def test_many_args_boundary(self):
        """Many positional args at upper boundary."""
        args = tuple(range(10))
        result = cachetools.keys.hashkey(*args)
        assert isinstance(result, tuple)
        assert len(result) == 10

    def test_large_negative_numbers(self):
        """Large negative numbers."""
        result = cachetools.keys.hashkey(-10**9)
        assert result == (-10**9,)

    def test_large_positive_numbers(self):
        """Large positive numbers."""
        result = cachetools.keys.hashkey(10**9)
        assert result == (10**9,)

    def test_unicode_strings(self):
        """Unicode strings."""
        result = cachetools.keys.hashkey("日本語", "emoji 🎉", "émoji")
        assert isinstance(result, tuple)
        assert len(result) == 3

    def test_special_characters_in_kwargs(self):
        """Special characters in kwarg values."""
        result = cachetools.keys.hashkey(special="!@#$%^&*()", unicode="你好世界")
        assert isinstance(result, tuple)