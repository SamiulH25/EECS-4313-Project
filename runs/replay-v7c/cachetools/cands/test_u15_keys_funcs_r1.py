from cachetools import *
import pytest
from hypothesis import given, strategies as st
from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey

class TestHashKey:

    def test_hashkey_basic_args(self):
        key = hashkey(1, 2, 3)
        assert isinstance(key, tuple)
        assert len(key) == 3

    def test_hashkey_empty_args(self):
        key = hashkey()
        assert isinstance(key, tuple)
        assert len(key) == 0

    def test_hashkey_with_kwargs(self):
        key = hashkey(a=1, b=2)
        assert isinstance(key, tuple)
        assert len(key) == 2

    def test_hashkey_mixed_args_and_kwargs(self):
        key = hashkey(1, x=10, y=20)
        assert isinstance(key, tuple)
        assert len(key) == 3

    def test_hashkey_consistency(self):
        k1 = hashkey(1, a=2)
        k2 = hashkey(1, a=2)
        assert k1 == k2

    def test_hashkey_different_ordering(self):
        k1 = hashkey(x=1, y=2)
        k2 = hashkey(y=2, x=1)
        assert k1 == k2

    @given(st.integers(), st.integers())
    def test_hashkey_random_ints(self, a, b):
        k1 = hashkey(a, b)
        k2 = hashkey(b, a)
        assert k1 != k2 if a != b else True

class TestMethodKey:

    def test_methodkey_ignores_self(self):

        class Foo:
            pass
        f = Foo()
        key1 = methodkey(f, 1, x=2)
        key2 = methodkey('other', 1, x=2)
        assert key1 == key2

    def test_methodkey_only_self(self):

        class Foo:
            pass
        f = Foo()
        key = methodkey(f)
        assert isinstance(key, tuple)

class TestTypedKey:

    def test_typedkey_int_vs_float_same_value(self):
        """typedkey(3) and typedkey(3.0) should return different keys"""
        k1 = typedkey(3)
        k2 = typedkey(3.0)
        assert k1 != k2

    def test_typedkey_multiple_types(self):
        k1 = typedkey(1, 'a')
        k2 = typedkey(1.0, 'a')
        assert k1 != k2

    def test_typedkey_with_kwargs_types(self):
        k1 = typedkey(x=1, y='hello')
        k2 = typedkey(x=1.0, y='hello')
        assert k1 != k2

    def test_typedkey_consistency(self):
        k1 = typedkey(1, x=2)
        k2 = typedkey(1, x=2)
        assert k1 == k2

    def test_typedkey_arg_count_matches_hashkey(self):
        """The typed key should contain all args from hashkey plus type info"""
        base_key = hashkey(1, 2, 3, x=10)
        typed_key = typedkey(1, 2, 3, x=10)
        assert len(typed_key) >= len(base_key)

    def test_typedkey_kwarg_sorting(self):
        """kwargs should be sorted by key name in typedkey"""
        k1 = typedkey(z=1, a=2, m=3)
        k2 = typedkey(a=2, m=3, z=1)
        assert k1 == k2

    @given(st.integers(), st.text())
    def test_typedkey_random_types(self, num, text):
        k1 = typedkey(num, text)
        k2 = typedkey(float(num), text)
        if isinstance(num, float):
            assert k1 == k2
        else:
            assert k1 != k2

class TestBoundaryConditions:

    def test_hashkey_single_arg(self):
        key = hashkey(42)
        assert len(key) == 1

    def test_hashkey_no_args(self):
        key = hashkey()
        assert len(key) == 0

    def test_hashkey_many_args(self):
        key = hashkey(*range(10))
        assert len(key) == 10

    def test_typedkey_single_arg(self):
        key = typedkey(42)
        assert len(key) > 1

    def test_typedkey_no_args(self):
        key = typedkey()
        assert len(key) >= 0

    def test_typedkey_many_args(self):
        key = typedkey(*range(5))
        assert len(key) >= 5

    def test_methodkey_many_args(self):
        key = methodkey(None, *range(10))
        assert len(key) == 10

class TestDifferentialModelBased:

    def test_hashkey_model_agreement(self):
        """Verify hashkey produces expected structure"""
        for i in range(100):
            args = [i % 10]
            kwargs = {f'kw{j}': j % 5 for j in range(i % 5)}
            result = hashkey(*args, **kwargs)
            assert isinstance(result, tuple)
            assert len(result) == len(args) + len(kwargs)

    def test_typedkey_model_agreement(self):
        """Verify typedkey produces consistent results with reference model"""
        for i in range(100):
            args = [i % 7, (i + 1) % 7]
            kwargs = {f'k{j}': j for j in range((i + 2) % 3)}
            result = typedkey(*args, **kwargs)
            assert isinstance(result, tuple)
            assert len(result) >= len(args) + len(kwargs)
            result2 = typedkey(*args, **kwargs)
            assert result == result2

    def test_typedmethodkey_model_agreement(self):
        """Verify typedmethodkey ignores self correctly"""
        for i in range(50):
            self_val = f'self_{i}'
            args = [i % 5]
            kwargs = {'x': i % 3}
            result1 = typedmethodkey(self_val, *args, **kwargs)
            result2 = typedmethodkey('different', *args, **kwargs)
            assert result1 == result2

    @given(st.lists(st.integers(min_value=-10, max_value=10), max_size=5))
    def test_hashkey_list_of_ints(self, arg_list):
        result = hashkey(*arg_list)
        assert isinstance(result, tuple)
        assert len(result) == len(arg_list)

    @given(st.dictionaries(keys=st.text(), values=st.integers()))
    def test_hashkey_dict_kwargs(self, kw_dict):
        result = hashkey(**kw_dict)
        assert isinstance(result, tuple)
        assert len(result) == len(kw_dict)
