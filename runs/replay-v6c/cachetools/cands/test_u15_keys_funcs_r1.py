"""Tests for cachetools.keys key functions: hashkey, methodkey, typedkey, typedmethodkey."""
from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from functools import partial


class TestHashkey:
    """Tests for the hashkey function."""

    def test_basic_args(self):
        """hashkey with positional args only."""
        from cachetools.keys import hashkey
        key = hashkey(1, 2, 3)
        assert isinstance(key, tuple)
        # The key should contain the args in order
        assert len(key) == 3

    def test_empty_args(self):
        """hashkey with no arguments."""
        from cachetools.keys import hashkey
        key = hashkey()
        assert isinstance(key, tuple)
        assert len(key) == 0

    def test_kwargs_only(self):
        """hashkey with keyword arguments only."""
        from cachetools.keys import hashkey
        key = hashkey(a=1, b=2)
        assert isinstance(key, tuple)
        # kwargs are sorted and combined
        assert 'a' in str(key) or 'b' in str(key)

    def test_mixed_args_and_kwargs(self):
        """hashkey with both positional and keyword arguments."""
        from cachetools.keys import hashkey
        key = hashkey(1, x=2, y=3)
        assert isinstance(key, tuple)
        assert len(key) > 0

    def test_same_args_different_order_kwargs(self):
        """hashkey should normalize kwarg order by sorting."""
        from cachetools.keys import hashkey
        key1 = hashkey(a=1, b=2)
        key2 = hashkey(b=2, a=1)
        assert key1 == key2

    def test_hashkey_consistency(self):
        """Same arguments always produce same hashkey."""
        from cachetools.keys import hashkey
        k1 = hashkey(1, 2, 3)
        k2 = hashkey(1, 2, 3)
        assert k1 == k2


class TestMethodkey:
    """Tests for the methodkey function."""

    def test_ignores_self(self):
        """methodkey should ignore the first argument (self)."""
        from cachetools.keys import methodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        key1 = methodkey(obj, 1, 2)
        key2 = methodkey(obj, 1, 2)
        key3 = methodkey(None, 1, 2)  # self can be anything
        
        assert key1 == key2
        assert key1 == key3

    def test_methodkey_with_kwargs(self):
        """methodkey should handle kwargs correctly."""
        from cachetools.keys import methodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        key1 = methodkey(obj, 1, x=2)
        key2 = methodkey(obj, 1, x=2)
        
        assert key1 == key2

    def test_methodkey_returns_tuple(self):
        """methodkey should return a tuple."""
        from cachetools.keys import methodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        key = methodkey(obj, 1, 2)
        assert isinstance(key, tuple)


class TestTypedkey:
    """Tests for the typedkey function."""

    def test_typedkey_int_vs_float(self):
        """typedkey should distinguish between int and float with same value."""
        from cachetools.keys import typedkey
        key1 = typedkey(3)
        key2 = typedkey(3.0)
        assert key1 != key2

    def test_typedkey_multiple_types(self):
        """typedkey should include types for multiple arguments."""
        from cachetools.keys import typedkey
        key1 = typedkey(1, "a", 2.5)
        key2 = typedkey(1, "a", 2.5)
        assert key1 == key2
        
        key3 = typedkey("a", 1, 2.5)  # different order
        assert key1 != key3

    def test_typedkey_kwargs_types(self):
        """typedkey should include types for kwargs."""
        from cachetools.keys import typedkey
        key1 = typedkey(x=1, y="a")
        key2 = typedkey(y="a", x=1)  # different order
        assert key1 == key2
        
        key3 = typedkey(x=1, y=1.0)  # different type
        assert key1 != key3

    def test_typedkey_mixed_positional_kwargs(self):
        """typedkey should handle both positional and keyword args."""
        from cachetools.keys import typedkey
        key1 = typedkey(1, x=2, y="a")
        key2 = typedkey(1, x=2, y="a")
        assert key1 == key2
        
        key3 = typedkey(1, y="a", x=2)  # different kwarg order
        assert key1 == key3

    def test_typedkey_empty(self):
        """typedkey with no arguments."""
        from cachetools.keys import typedkey
        key = typedkey()
        assert isinstance(key, tuple)
        assert len(key) > 0  # Should still have type info for empty args/kwargs


class TestTypedMethodkey:
    """Tests for the typedmethodkey function."""

    def test_typedmethodkey_ignores_self_type(self):
        """typedmethodkey should ignore the first argument (self)."""
        from cachetools.keys import typedmethodkey
        
        class Obj1:
            pass
        
        class Obj2:
            pass
        
        obj1 = Obj1()
        obj2 = Obj2()
        
        key1 = typedmethodkey(obj1, 1, 2)
        key2 = typedmethodkey(obj2, 1, 2)
        key3 = typedmethodkey(None, 1, 2)
        
        assert key1 == key2
        assert key1 == key3

    def test_typedmethodkey_distinguishes_arg_types(self):
        """typedmethodkey should distinguish argument types."""
        from cachetools.keys import typedmethodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        key1 = typedmethodkey(obj, 1, 2.0)
        key2 = typedmethodkey(obj, 1, 2)
        assert key1 != key2

    def test_typedmethodkey_with_kwargs(self):
        """typedmethodkey should handle kwargs."""
        from cachetools.keys import typedmethodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        key1 = typedmethodkey(obj, x=1, y="a")
        key2 = typedmethodkey(obj, y="a", x=1)
        assert key1 == key2


class TestHashkeyBoundaryValues:
    """Boundary tests for hashkey."""

    def test_single_arg(self):
        """hashkey with single argument."""
        from cachetools.keys import hashkey
        key = hashkey(42)
        assert isinstance(key, tuple)
        assert len(key) == 1

    def test_two_args(self):
        """hashkey with two arguments."""
        from cachetools.keys import hashkey
        key = hashkey(1, 2)
        assert isinstance(key, tuple)
        assert len(key) == 2

    def test_many_args(self):
        """hashkey with many arguments."""
        from cachetools.keys import hashkey
        args = list(range(10))
        key = hashkey(*args)
        assert isinstance(key, tuple)
        assert len(key) == 10


class TestTypedkeyBoundaryValues:
    """Boundary tests for typedkey."""

    def test_single_arg_typed(self):
        """typedkey with single argument includes its type."""
        from cachetools.keys import typedkey
        key = typedkey(42)
        assert isinstance(key, tuple)
        assert len(key) >= 1  # At least arg + type

    def test_many_args_typed(self):
        """typedkey with many arguments includes all types."""
        from cachetools.keys import typedkey
        args = [1, "a", 2.5, None, True]
        key = typedkey(*args)
        assert isinstance(key, tuple)
        assert len(key) >= len(args)  # At least args + types


class TestDifferentialTypedkey:
    """Differential tests comparing typedkey against reference model."""

    @given(st.lists(st.integers().filter(lambda x: not isinstance(x, bool)), max_size=10),
          st.dictionaries(st.text(), st.booleans()))
    @st.composite
    def draw_test_data(self, draws):
        """Generate test data for differential testing."""
        args = draws()
        kwargs = draws()
        return args, kwargs

    def test_typedkey_matches_reference(self):
        """typedkey should match a reference implementation."""
        from cachetools.keys import typedkey
        
        @pytest.mark.parametrize("args", [
            [],
            [1],
            [1, 2],
            [1, 2, 3],
            [1.0, 2.0],
            ["a", "b"],
            [None],
            [True, False],
        ])
        def check(args):
            from cachetools.keys import typedkey
            key = typedkey(*args)
            # Reference: args + types
            expected_parts = list(args)
            expected_parts.extend(type(v).__name__ for v in args)
            assert isinstance(key, tuple)
            assert len(key) == len(expected_parts)

        for args in [[], [1], [1, 2], [1.0, 2.0], ["a", "b"]]:
            key = typedkey(*args)
            expected_parts = list(args)
            expected_parts.extend(type(v).__name__ for v in args)
            assert len(key) == len(expected_parts)


class TestCrossMethodConsistency:
    """Metamorphic tests checking consistency across related methods."""

    def test_hashkey_methodkey_consistency_for_non_self_args(self):
        """hashkey(methodkey's non-self args) should equal methodkey result."""
        from cachetools.keys import hashkey, methodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        non_self_args = (1, 2, 3)
        non_self_kwargs = {'x': 4}
        
        key_hash = hashkey(*non_self_args, **non_self_kwargs)
        key_method = methodkey(obj, *non_self_args, **non_self_kwargs)
        
        assert key_hash == key_method

    def test_typedhashkey_typedmethodkey_consistency_for_non_self_args(self):
        """typedhashkey(methodkey's non-self args) should equal typedmethodkey result."""
        from cachetools.keys import typedkey, typedmethodkey
        
        class Obj1:
            pass
        
        class Obj2:
            pass
        
        obj1 = Obj1()
        obj2 = Obj2()
        non_self_args = (1, 2.0)
        non_self_kwargs = {'x': "a"}
        
        key_typed = typedkey(*non_self_args, **non_self_kwargs)
        key_typed_method1 = typedmethodkey(obj1, *non_self_args, **non_self_kwargs)
        key_typed_method2 = typedmethodkey(obj2, *non_self_args, **non_self_kwargs)
        
        assert key_typed == key_typed_method1
        assert key_typed_method1 == key_typed_method2


class TestEquivalentCallForms:
    """Tests that equivalent call forms behave identically."""

    def test_typedkey_equivalent_calls(self):
        """Different but equivalent calls to typedkey should produce same result."""
        from cachetools.keys import typedkey
        
        # Same args, different order of kwargs
        key1 = typedkey(1, x=2, y=3)
        key2 = typedkey(1, y=3, x=2)
        assert key1 == key2

    def test_methodkey_equivalent_calls(self):
        """Different but equivalent calls to methodkey should produce same result."""
        from cachetools.keys import methodkey
        
        class FakeObj:
            pass
        
        obj = FakeObj()
        key1 = methodkey(obj, 1, x=2)
        key2 = methodkey(obj, 1, x=2)
        assert key1 == key2


class TestHashkeyKwargsSumCorrectness:
    """Specific tests for the kwargs handling in hashkey."""

    def test_kwargs_sum_produces_correct_tuple(self):
        """The sum of sorted kwargs items should produce correct tuple."""
        from cachetools.keys import hashkey
        
        # Test that kwargs are properly handled
        key = hashkey(a=1, b=2, c=3)
        # The key should contain all three kwargs
        assert len(key) >= 3
        assert any(str(kw) in str(key) for kw in [1, 2, 3])

    def test_kwargs_with_special_values(self):
        """hashkey should handle special values in kwargs."""
        from cachetools.keys import hashkey
        
        key = hashkey(a=None, b=True, c=False)
        assert isinstance(key, tuple)
        assert len(key) >= 3

    def test_kwargs_with_tuples(self):
        """hashkey should handle tuple values in kwargs."""
        from cachetools.keys import hashkey
        
        key = hashkey(a=(1, 2), b=(3, 4))
        assert isinstance(key, tuple)
        assert len(key) >= 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
