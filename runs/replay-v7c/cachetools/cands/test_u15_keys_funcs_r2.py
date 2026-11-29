from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey


# Reference implementation for hashkey
def ref_hashkey(*args, **kwargs):
    from cachetools.keys import _kwmark
    if kwargs:
        return tuple(args + sum(sorted(kwargs.items()), _kwmark))
    else:
        return tuple(args)


# Reference implementation for typedkey
def ref_typedkey(*args, **kwargs):
    key = ref_hashkey(*args, **kwargs)
    key += tuple(type(v) for v in args)
    key += tuple(type(v) for _, v in sorted(kwargs.items()))
    return key


class TestHashKeyKwargsBoundary:
    """Test boundary behavior when kwargs are present."""

    def test_hashkey_empty_kwargs_returns_args_only(self):
        # When no kwargs, should only contain args
        result = hashkey(1, 2, 3)
        expected = ref_hashkey(1, 2, 3)
        assert result == expected

    def test_hashkey_single_kwarg(self):
        # Single kwarg should produce correct combined tuple
        result = hashkey(a=1)
        expected = ref_hashkey(a=1)
        assert result == expected

    def test_hashkey_many_kwargs(self):
        # Multiple kwargs should be sorted and combined correctly
        result = hashkey(x=3, y=1, z=2)
        expected = ref_hashkey(x=3, y=1, z=2)
        assert result == expected

    def test_hashkey_args_and_kwargs_boundary(self):
        # Boundary case: both args and kwargs present
        result = hashkey(1, a=2, b=3)
        expected = ref_hashkey(1, a=2, b=3)
        assert result == expected

    def test_hashkey_empty_args_with_kwargs(self):
        # Empty args but with kwargs - should not crash
        result = hashkey(a=1, b=2)
        expected = ref_hashkey(a=1, b=2)
        assert result == expected


class TestTypedKeyTypeCount:
    """Test that typedkey includes type information correctly."""

    def test_typedkey_arg_types_count_matches_args(self):
        # Each arg should contribute exactly one type
        result = typedkey(1, "hello", 3.14)
        # Count the type components in the result (excluding the base hashkey part)
        # We check by comparing with reference which is known correct
        expected = ref_typedkey(1, "hello", 3.14)
        assert result == expected

    def test_typedkey_kwargs_types_count_matches_kwargs(self):
        # Each kwarg should contribute exactly one type
        result = typedkey(a=1, b="test", c=3.0)
        expected = ref_typedkey(a=1, b="test", c=3.0)
        assert result == expected

    def test_typedkey_no_type_components_for_same_value_different_types(self):
        # Same value, different types should produce different keys
        int_key = typedkey(1)
        float_key = typedkey(1.0)
        assert int_key != float_key

    def test_typedkey_consistent_type_inclusion(self):
        # Repeated calls should produce consistent results
        key1 = typedkey(1, a=2, b=3)
        key2 = typedkey(1, a=2, b=3)
        assert key1 == key2


class TestMethodKeyIgnoresSelf:
    """Test that methodkey ignores self parameter."""

    def test_methodkey_ignores_self_different_objects(self):
        # Different self objects should produce same key for same args
        obj1 = object()
        obj2 = object()
        key1 = methodkey(obj1, 1, x=2)
        key2 = methodkey(obj2, 1, x=2)
        assert key1 == key2

    def test_methodkey_ignores_self_none_vs_object(self):
        # None vs object as self should still produce same key for same args
        key1 = methodkey(None, 1, a=2)
        key2 = methodkey(object(), 1, a=2)
        assert key1 == key2

    def test_methodkey_only_self(self):
        # Only self, no other args
        obj = object()
        key = methodkey(obj)
        # Should just use default empty args/kwargs handling
        assert key == ref_hashkey()


class TestTypedMethodKeyIgnoresSelf:
    """Test that typedmethodkey ignores self parameter."""

    def test_typedmethodkey_ignores_self_different_objects(self):
        # Different self objects should produce same key for same args
        obj1 = object()
        obj2 = object()
        key1 = typedmethodkey(obj1, 1, x=2)
        key2 = typedmethodkey(obj2, 1, x=2)
        assert key1 == key2

    def test_typedmethodkey_type_of_self_ignored(self):
        # Type of self should not affect the key
        key1 = typedmethodkey("string_obj", 1)
        key2 = typedmethodkey(123, 1)
        assert key1 == key2

    def test_typedmethodkey_consistency_across_calls(self):
        # Multiple calls with same args should produce same key
        obj = object()
        key1 = typedmethodkey(obj, 1, a=2)
        key2 = typedmethodkey(obj, 1, a=2)
        key3 = typedmethodkey(obj, 1, a=2)
        assert key1 == key2 == key3


class TestHashKeyDeterminism:
    """Test determinism of hashkey across repeated calls."""

    def test_hashkey_deterministic_multiple_calls(self):
        # Same inputs should always produce same output
        inputs = [(1,), (1, 2), (1, 2, 3), ("a", "b"), (1, "a")]
        for inp in inputs:
            key1 = hashkey(*inp)
            key2 = hashkey(*inp)
            key3 = hashkey(*inp)
            assert key1 == key2 == key3

    def test_hashkey_kwargs_deterministic(self):
        # Kwargs should be deterministic
        key1 = hashkey(a=1, b=2, c=3)
        key2 = hashkey(a=1, b=2, c=3)
        assert key1 == key2

    def test_hashkey_mixed_deterministic(self):
        # Mixed args and kwargs should be deterministic
        key1 = hashkey(1, a=2, b=3)
        key2 = hashkey(1, a=2, b=3)
        assert key1 == key2


class TestTypedKeyDeterminism:
    """Test determinism of typedkey across repeated calls."""

    def test_typedkey_deterministic_multiple_calls(self):
        # Same inputs should always produce same output
        inputs = [(1,), (1, 2), (1, 2, 3), ("a", "b"), (1, "a")]
        for inp in inputs:
            key1 = typedkey(*inp)
            key2 = typedkey(*inp)
            key3 = typedkey(*inp)
            assert key1 == key2 == key3

    def test_typedkey_kwargs_deterministic(self):
        # Kwargs should be deterministic
        key1 = typedkey(a=1, b=2, c=3)
        key2 = typedkey(a=1, b=2, c=3)
        assert key1 == key2

    def test_typedkey_mixed_deterministic(self):
        # Mixed args and kwargs should be deterministic
        key1 = typedkey(1, a=2, b=3)
        key2 = typedkey(1, a=2, b=3)
        assert key1 == key2


@given(st.lists(st.integers().filter(lambda x: abs(x) < 100), max_size=10))
def test_hashkey_random_ints_model_agreement(args_list):
    """Random model-based test for hashkey."""
    args = tuple(args_list)
    result = hashkey(*args)
    expected = ref_hashkey(*args)
    assert result == expected, f"Mismatch for {args}: got {result}, expected {expected}"


@given(st.dictionaries(keys=st.sampled_from(["a", "b", "c", "x", "y"]), values=st.integers().filter(lambda x: abs(x) < 100), max_size=5))
def test_hashkey_random_kwargs_model_agreement(kwargs_dict):
    """Random model-based test for hashkey with kwargs."""
    kwargs = dict(kwargs_dict)
    result = hashkey(**kwargs)
    expected = ref_hashkey(**kwargs)
    assert result == expected, f"Mismatch for {kwargs}: got {result}, expected {expected}"


@given(st.lists(st.just(int).map(lambda x: x if isinstance(x, int) else float(x)).filter(lambda x: isinstance(x, (int, float))), max_size=8))
def test_typedkey_random_int_floats_model_agreement(args_list):
    """Random model-based test for typedkey with ints and floats."""
    args = tuple(args_list)
    result = typedkey(*args)
    expected = ref_typedkey(*args)
    assert result == expected, f"Mismatch for {args}: got {result}, expected {expected}"


@given(st.lists(st.sampled_from([str, int, float, bool]), min_size=1, max_size=5))
def test_typedkey_random_types_model_agreement(types_list):
    """Random model-based test for typedkey with various types."""
    args = [types_list[i % len(types_list)](i) for i in range(len(types_list))]
    result = typedkey(*args)
    expected = ref_typedkey(*args)
    assert result == expected, f"Mismatch for {args}: got {result}, expected {expected}"


class TestHashKeyEdgeCases:
    """Test edge cases for hashkey."""

    def test_hashkey_no_args(self):
        # No arguments should work
        result = hashkey()
        expected = ref_hashkey()
        assert result == expected

    def test_hashkey_one_arg(self):
        # Single argument
        result = hashkey(42)
        expected = ref_hashkey(42)
        assert result == expected

    def test_hashkey_many_args(self):
        # Many arguments
        result = hashkey(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
        expected = ref_hashkey(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
        assert result == expected

    def test_hashkey_empty_string_kwarg(self):
        # Empty string as kwarg value
        result = hashkey(name="")
        expected = ref_hashkey(name="")
        assert result == expected

    def test_hashkey_zero_as_kwarg(self):
        # Zero as kwarg value
        result = hashkey(count=0)
        expected = ref_hashkey(count=0)
        assert result == expected

    def test_hashkey_false_as_kwarg(self):
        # False as kwarg value
        result = hashkey(flag=False)
        expected = ref_hashkey(flag=False)
        assert result == expected

    def test_hashkey_none_as_kwarg(self):
        # None as kwarg value
        result = hashkey(value=None)
        expected = ref_hashkey(value=None)
        assert result == expected