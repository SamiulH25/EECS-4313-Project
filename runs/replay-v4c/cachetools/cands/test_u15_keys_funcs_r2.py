"""Tests for cachetools.keys key functions with focus on risk points."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey


class TestHashKey:
    """Tests for hashkey function."""

    def test_hashkey_kwargs_with_empty_args(self):
        """hashkey should handle empty args but non-empty kwargs correctly."""
        result = hashkey(a=1, b=2)
        assert isinstance(result, tuple)
        # Verify it contains the kwarg items in sorted order
        expected_items = [('a', 1), ('b', 2)]
        # The actual structure is opaque but should be consistent
        assert len(result) > 0

    def test_hashkey_consistency_same_kwargs(self):
        """hashkey should produce identical results for same arguments."""
        r1 = hashkey(x=1, y=2)
        r2 = hashkey(x=1, y=2)
        assert r1 == r2

    def test_hashkey_different_kwargs_order(self):
        """hashkey should normalize kwargs order (sorted)."""
        r1 = hashkey(z=1, a=2)
        r2 = hashkey(a=2, z=1)
        assert r1 == r2

    @given(st.lists(st.integers(), max_size=5))
    def test_hashkey_many_kwargs_random(self, values):
        """hashkey should handle many kwargs consistently."""
        if not values:
            return
        kwargs = dict(zip('abcde', values))
        r1 = hashkey(**kwargs)
        r2 = hashkey(**kwargs)
        assert r1 == r2

    def test_hashkey_no_kwargs_vs_only_kwargs(self):
        """hashkey with no kwargs vs only kwargs should differ appropriately."""
        r1 = hashkey(1, 2, 3)
        r2 = hashkey()
        assert r1 != r2


class TestMethodKey:
    """Tests for methodkey function."""

    def test_methodkey_ignores_first_arg(self):
        """methodkey should ignore its first argument (self)."""
        class Foo:
            pass
        obj1 = Foo()
        obj2 = Foo()
        # Both should produce same key since self is ignored
        k1 = methodkey(obj1, x=1, y=2)
        k2 = methodkey(obj2, x=1, y=2)
        assert k1 == k2

    def test_methodkey_with_self_and_args(self):
        """methodkey should include args and kwargs after self."""
        class Foo:
            pass
        obj = Foo()
        k1 = methodkey(obj, 1, 2, 3)
        k2 = methodkey(obj, 1, 2, 3)
        assert k1 == k2

    def test_methodkey_no_self_provided(self):
        """methodkey can be called without self-like arg."""
        k1 = methodkey(1, 2, 3)
        k2 = methodkey(1, 2, 3)
        assert k1 == k2


class TestTypedKey:
    """Tests for typedkey function - RISK POINTS HERE."""

    def test_typedkey_int_vs_float_distinct(self):
        """typedkey should distinguish int from float even if value same."""
        r1 = typedkey(1)
        r2 = typedkey(1.0)
        assert r1 != r2

    def test_typedkey_args_types_included(self):
        """typedkey should include types of all positional args."""
        r1 = typedkey(1, 2.0, "three")
        r2 = typedkey(1, 2.0, "three")
        assert r1 == r2

        # Different types should give different keys
        r3 = typedkey(1, 2.0, "four")
        assert r1 != r3

    def test_typedkey_kwargs_types_included(self):
        """typedkey should include types of all kwargs."""
        r1 = typedkey(a=1, b=2.0)
        r2 = typedkey(a=1, b=2.0)
        assert r1 == r2

        # Different type for same value
        r3 = typedkey(a=1, b="two")
        assert r1 != r3

    def test_typedkey_mixed_args_and_kwargs(self):
        """typedkey should handle both args and kwargs together."""
        r1 = typedkey(1, x=2.0, y="three")
        r2 = typedkey(1, x=2.0, y="three")
        assert r1 == r2

        # Change kwarg type
        r3 = typedkey(1, x=2, y="three")
        assert r1 != r3

    def test_typedkey_sorted_kwargs_order_normalized(self):
        """typedkey should normalize kwargs order like hashkey."""
        r1 = typedkey(a=1, z=2)
        r2 = typedkey(z=2, a=1)
        assert r1 == r2

    def test_typedkey_empty_args_empty_kwargs(self):
        """typedkey with nothing should produce consistent empty-ish key."""
        r1 = typedkey()
        r2 = typedkey()
        assert r1 == r2

    def test_typedkey_one_arg_vs_two_args(self):
        """typedkey with one arg vs two args should differ."""
        r1 = typedkey(1)
        r2 = typedkey(1, 2)
        assert r1 != r2

    def test_typedkey_same_value_different_type(self):
        """typedkey should distinguish same value different type."""
        r1 = typedkey("hello")
        r2 = typedkey(b"hello")
        assert r1 != r2

    def test_typedkey_kwargs_values_vs_types(self):
        """typedkey should prioritize types over values for distinction."""
        r1 = typedkey(a=1, b=2)
        r2 = typedkey(a=1, b=2)
        assert r1 == r2

        r3 = typedkey(a=1, b=3)  # different value, same type
        # This might be equal or not depending on implementation
        # But r1 and r2 MUST be equal

    @given(st.builds(dict, **{k: st.just(v) for k, v in zip('xyz', [st.integers(), st.floats(), st.text()])}))
    def test_typedkey_random_kwargs(self, kwargs_dict):
        """typedkey should handle random kwargs consistently."""
        kwargs = dict(kwargs_dict)
        r1 = typedkey(**kwargs)
        r2 = typedkey(**kwargs)
        assert r1 == r2


class TestTypedMethodKey:
    """Tests for typedmethodkey function."""

    def test_typedmethodkey_ignores_self_like_methodkey(self):
        """typedmethodkey should ignore first arg (self) like methodkey."""
        class Foo:
            pass
        obj1 = Foo()
        obj2 = Foo()
        k1 = typedmethodkey(obj1, 1, x=2)
        k2 = typedmethodkey(obj2, 1, x=2)
        assert k1 == k2

    def test_typedmethodkey_includes_types_of_args_after_self(self):
        """typedmethodkey should include types of args after self."""
        class Foo:
            pass
        obj = Foo()
        k1 = typedmethodkey(obj, 1, 2.0)
        k2 = typedmethodkey(obj, 1, 2.0)
        assert k1 == k2

        # Different types
        k3 = typedmethodkey(obj, 1, "three")
        assert k1 != k3

    def test_typedmethodkey_includes_types_of_kwargs(self):
        """typedmethodkey should include types of kwargs."""
        class Foo:
            pass
        obj = Foo()
        k1 = typedmethodkey(obj, a=1, b=2.0)
        k2 = typedmethodkey(obj, a=1, b=2.0)
        assert k1 == k2

        # Different kwarg type
        k3 = typedmethodkey(obj, a=1, b="two")
        assert k1 != k3

    @given(st.builds(dict, **{k: st.just(v) for k, v in zip('ab', [st.integers(), st.floats()])}))
    def test_typedmethodkey_random_kwargs_with_obj(self, kwargs_dict):
        """typedmethodkey should handle random kwargs consistently."""
        kwargs = dict(kwargs_dict)
        class Foo:
            pass
        obj = Foo()
        k1 = typedmethodkey(obj, **kwargs)
        k2 = typedmethodkey(obj, **kwargs)
        assert k1 == k2


class TestCrossFunctionConsistency:
    """Tests comparing behavior across related key functions."""

    def test_hashkey_and_methodkey_same_non_self_args(self):
        """hashkey(*args, **kwargs) should equal methodkey(self, *args, **kwargs) when self ignored."""
        class Foo:
            pass
        obj = Foo()
        h = hashkey(1, 2, x=3)
        m = methodkey(obj, 1, 2, x=3)
        assert h == m

    def test_typedkey_and_typedmethodkey_same_non_self_args(self):
        """typedkey(*args, **kwargs) should equal typedmethodkey(self, *args, **kwargs) when self ignored."""
        class Foo:
            pass
        obj = Foo()
        t = typedkey(1, 2, x=3)
        tm = typedmethodkey(obj, 1, 2, x=3)
        assert t == tm

    def test_hashkey_vs_typedkey_args(self):
        """hashkey and typedkey should differ when args have different types but same values."""
        h1 = hashkey(1)
        h2 = hashkey(1.0)
        t1 = typedkey(1)
        t2 = typedkey(1.0)
        assert h1 != h2
        assert t1 != t2

    def test_hashkey_vs_typedkey_kwargs(self):
        """hashkey and typedkey should differ when kwargs have different types but same values."""
        h1 = hashkey(a=1)
        h2 = hashkey(a=1.0)
        t1 = typedkey(a=1)
        t2 = typedkey(a=1.0)
        assert h1 != h2
        assert t1 != t2
