from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey


# Reference implementation of hashkey that doesn't use the sum trick
def ref_hashkey(*args, **kwargs):
    if kwargs:
        sorted_kwargs = sorted(kwargs.items())
        kw_parts = []
        for k, v in sorted_kwargs:
            kw_parts.append((k, v))
        return tuple(args) + tuple(kw_parts)
    else:
        return tuple(args)


# Reference implementation of typedkey that doesn't use the sum trick
def ref_typedkey(*args, **kwargs):
    key = ref_hashkey(*args, **kwargs)
    type_args = tuple(type(v) for v in args)
    type_kwargs = tuple((k, type(v)) for k, v in sorted(kwargs.items()))
    return key + type_args + type_kwargs


class TestHashKeyRiskPoints:
    """Tests targeting L41 risk point: args + sum(sorted(kwargs.items()), _kwmark)"""

    def test_hashkey_kwargs_single_item(self):
        """Test hashkey with single kwarg matches reference."""
        result = hashkey(1, b=2)
        expected = ref_hashkey(1, b=2)
        assert result == expected

    def test_hashkey_kwargs_multiple_items(self):
        """Test hashkey with multiple kwargs matches reference."""
        result = hashkey(1, a=2, b=3)
        expected = ref_hashkey(1, a=2, b=3)
        assert result == expected

    def test_hashkey_kwargs_empty(self):
        """Test hashkey with no kwargs matches reference."""
        result = hashkey(1, 2)
        expected = ref_hashkey(1, 2)
        assert result == expected

    def test_hashkey_kwargs_sorted_consistency(self):
        """Test that hashkey produces same result regardless of arg order (sorted)."""
        r1 = hashkey(a=1, b=2, c=3)
        r2 = hashkey(c=3, a=1, b=2)
        r3 = hashkey(b=2, c=3, a=1)
        assert r1 == r2 == r3

    @given(st.integers(), st.integers(), st.integers())
    @st.composite
    def test_hashkey_random_kwargs(self, draw):
        """Random kwargs test against reference."""
        n = draw()
        args = [draw()] * n
        kwargs = {f"kw{i}": draw() for i in range(n)}
        result = hashkey(*args, **kwargs)
        expected = ref_hashkey(*args, **kwargs)
        assert result == expected


class TestTypedKeyRiskPoints:
    """Tests targeting L55 and L56 risk points: type extraction from args and kwargs"""

    def test_typedkey_single_arg_type(self):
        """Test typedkey captures type of single arg."""
        result = typedkey(1)
        # Should include type(1) which is int
        assert isinstance(result, tuple)
        # Check that types are included after the base hashkey part
        assert len(result) > 0

    def test_typedkey_int_vs_float_types(self):
        """Test typedkey distinguishes between int and float types."""
        r1 = typedkey(1)
        r2 = typedkey(1.0)
        assert r1 != r2

    def test_typedkey_kwargs_type_inclusion(self):
        """Test typedkey includes types of keyword arguments."""
        r1 = typedkey(a=1, b=2)
        r2 = typedkey(a=1.0, b=2.0)
        # Different types should produce different keys
        assert r1 != r2

    def test_typedkey_mixed_positional_kwargs_types(self):
        """Test typedkey handles mixed positional and keyword types correctly."""
        r1 = typedkey(1, 2.0, x="hello", y=True)
        r2 = typedkey(1, 2.0, x="world", y=False)
        # Same types but different values -> different keys
        assert r1 != r2

    def test_typedkey_same_types_different_values(self):
        """Test that same types with different values produce different keys."""
        r1 = typedkey(1, "a")
        r2 = typedkey(2, "b")
        assert r1 != r2

    def test_typedkey_empty_args_and_kwargs(self):
        """Test typedkey with no args and no kwargs."""
        result = typedkey()
        assert isinstance(result, tuple)
        assert len(result) >= 0

    def test_typedkey_many_args_types(self):
        """Test typedkey with many args captures all types."""
        result = typedkey(1, 2.0, "str", True, None)
        assert isinstance(result, tuple)
        # Should have base key + 5 types
        assert len(result) > 5

    @given(st.integers(), st.floats(), st.text())
    def test_typedkey_random_types_consistency(self, x, y, z):
        """Random typedkey test against reference."""
        args = [x, y, z]
        kwargs = {"k1": x, "k2": y, "k3": z}
        result = typedkey(*args, **kwargs)
        expected = ref_typedkey(*args, **kwargs)
        assert result == expected


class TestMethodKeyRiskPoints:
    """Tests for methodkey ensuring self is ignored."""

    def test_methodkey_ignores_self(self):
        """Test methodkey ignores the first argument (self)."""
        class Foo:
            pass
        
        obj1 = Foo()
        obj2 = Foo()
        
        result1 = methodkey(obj1, 1, 2)
        result2 = methodkey(obj2, 1, 2)
        
        assert result1 == result2

    def test_methodkey_with_kwargs(self):
        """Test methodkey handles kwargs correctly while ignoring self."""
        class Foo:
            pass
        
        obj1 = Foo()
        obj2 = Foo()
        
        result1 = methodkey(obj1, x=1, y=2)
        result2 = methodkey(obj2, x=1, y=2)
        
        assert result1 == result2

    def test_methodkey_distinguishes_non_self_args(self):
        """Test methodkey still distinguishes non-self arguments."""
        class Foo:
            pass
        
        obj1 = Foo()
        obj2 = Foo()
        
        result1 = methodkey(obj1, 1)
        result2 = methodkey(obj2, 2)
        
        assert result1 != result2


class TestTypedMethodKeyRiskPoints:
    """Tests for typedmethodkey ensuring self is ignored but types captured."""

    def test_typedmethodkey_ignores_self_type(self):
        """Test typedmethodkey ignores the type of self."""
        class Foo:
            pass
        
        obj1 = Foo()
        obj2 = object()
        
        result1 = typedmethodkey(obj1, 1)
        result2 = typedmethodkey(obj2, 1)
        
        # Types of obj1 and obj2 differ but should be ignored
        assert result1 == result2

    def test_typedmethodkey_captures_arg_types(self):
        """Test typedmethodkey captures types of non-self arguments."""
        class Foo:
            pass
        
        obj1 = Foo()
        obj2 = Foo()
        
        result1 = typedmethodkey(obj1, 1)
        result2 = typedmethodkey(obj2, 1.0)
        
        assert result1 != result2

    def test_typedmethodkey_with_kwargs_types(self):
        """Test typedmethodkey captures types of kwargs."""
        class Foo:
            pass
        
        obj1 = Foo()
        obj2 = Foo()
        
        result1 = typedmethodkey(obj1, x=1)
        result2 = typedmethodkey(obj2, x=1.0)
        
        assert result1 != result2


class TestConsistencyAndBoundaries:
    """Cross-method consistency tests at boundaries."""

    def test_methodkey_equivalent_to_hashkey_for_non_self(self):
        """Test methodkey behaves like hashkey for non-self args."""
        class Foo:
            pass
        
        obj = Foo()
        result_method = methodkey(obj, 1, 2, x=3)
        result_hash = hashkey(1, 2, x=3)
        
        assert result_method == result_hash

    def test_typedmethodkey_equivalent_to_typedkey_for_non_self(self):
        """Test typedmethodkey behaves like typedkey for non-self args."""
        class Foo:
            pass
        
        obj = Foo()
        result_method = typedmethodkey(obj, 1, 2.0, x="test")
        result_typed = typedkey(1, 2.0, x="test")
        
        assert result_method == result_typed

    def test_hashkey_empty_args(self):
        """Test hashkey with no args returns empty tuple."""
        result = hashkey()
        assert result == ()

    def test_hashkey_only_kwargs(self):
        """Test hashkey with only kwargs works correctly."""
        result = hashkey(a=1, b=2)
        assert isinstance(result, tuple)
        assert len(result) > 0

    def test_typedkey_empty_input(self):
        """Test typedkey with no args and no kwargs."""
        result = typedkey()
        assert isinstance(result, tuple)

    def test_typedhashkey_typedmethodkey_boundary(self):
        """Test typedkey and typedmethodkey agree when self has same type."""
        class Foo:
            pass
        
        obj = Foo()
        result_typed = typedkey(obj, 1)
        result_typed_method = typedmethodkey(obj, 1)
        
        # typedmethodkey should ignore self, so it's just typedkey(1)
        assert result_typed_method == typedkey(1)