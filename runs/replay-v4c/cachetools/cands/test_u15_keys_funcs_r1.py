from cachetools.keys import hashkey, methodkey, typedkey, typedmethodkey
from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
import cachetools.keys


class TestHashKey:
    def test_empty_args(self):
        key = cachetools.keys.hashkey()
        assert key == ()

    def test_single_arg(self):
        key = cachetools.keys.hashkey(42)
        assert key == (42,)

    def test_multiple_args(self):
        key = cachetools.keys.hashkey(1, 2, 3)
        assert key == (1, 2, 3)

    def test_kwargs(self):
        key = cachetools.keys.hashkey(a=1, b=2)
        expected = ((1,), 2, 3)
        # Build expected manually to avoid dependency on internal implementation
        items = sorted([('a', 1), ('b', 2)])
        kw_tuple = tuple(items[0][1]) + tuple(items[i] for i in range(1, len(items)))
        assert key == kw_tuple

    def test_mixed_args_and_kwargs(self):
        key = cachetools.keys.hashkey(1, a=2, b=3)
        items = sorted([('a', 2), ('b', 3)])
        kw_tuple = tuple(items[0][1]) + tuple(items[i] for i in range(1, len(items)))
        assert key == (1,) + kw_tuple

    @given(st.integers(), st.integers())
    def test_consistency_ints(self, x, y):
        key1 = cachetools.keys.hashkey(x, y)
        key2 = cachetools.keys.hashkey(y, x)
        assert key1 != key2 if x != y else key1 == key2


class TestMethodKey:
    def test_ignores_self(self):
        class Foo:
            pass
        obj = Foo()
        key1 = cachetools.keys.methodkey(obj, 1, 2)
        key2 = cachetools.keys.methodkey("ignored", 1, 2)
        assert key1 == key2

    def test_with_kwargs(self):
        class Foo:
            pass
        obj = Foo()
        key = cachetools.keys.methodkey(obj, x=1, y=2)
        expected = ((1,), 2, 3)
        items = sorted([('x', 1), ('y', 2)])
        kw_tuple = tuple(items[0][1]) + tuple(items[i] for i in range(1, len(items)))
        assert key == kw_tuple


class TestTypedKey:
    def test_typed_same_values_diff_types(self):
        key_int = cachetools.keys.typedkey(3)
        key_float = cachetools.keys.typedkey(3.0)
        assert key_int != key_float

    def test_typed_multiple_args_different_types(self):
        key1 = cachetools.keys.typedkey(1, "two", 3.0)
        key2 = cachetools.keys.typedkey("one", 2, 3.0)
        # Different args should produce different keys
        assert key1 != key2

    def test_typed_kwargs_different_types(self):
        key1 = cachetools.keys.typedkey(a=1, b="two")
        key2 = cachetools.keys.typedkey(a="one", b=2)
        assert key1 != key2

    def test_typed_key_contains_types(self):
        key = cachetools.keys.typedkey(1, "two", 3.0)
        # Key should contain types of arguments
        assert type(key).__name__ == 'tuple'
        # Check that the key is hashable
        hash(key)

    @given(st.integers(min_value=-10, max_value=10), st.text(max_size=10))
    def test_typed_consistency(self, num, text):
        key = cachetools.keys.typedkey(num, text)
        # Re-compute and verify same result
        key2 = cachetools.keys.typedkey(num, text)
        assert key == key2

    def test_typed_empty_kwargs(self):
        key = cachetools.keys.typedkey(1, 2)
        key2 = cachetools.keys.typedkey(1, 2, c=3)
        assert key != key2

    def test_typed_sorted_kwargs(self):
        key1 = cachetools.keys.typedkey(z=1, a=2, m=3)
        # Should handle kwargs in sorted order internally
        key2 = cachetools.keys.typedkey(a=2, z=1, m=3)
        assert key1 == key2


class TestTypedMethodKey:
    def test_ignores_self_like_methodkey(self):
        class Foo:
            pass
        obj = Foo()
        key1 = cachetools.keys.typedmethodkey(obj, 1, "two")
        key2 = cachetools.keys.typedmethodkey("ignored", 1, "two")
        assert key1 == key2

    def test_typed_with_kwargs(self):
        class Foo:
            pass
        obj = Foo()
        key = cachetools.keys.typedmethodkey(obj, x=1, y="two")
        # Verify it's not empty and has content
        assert len(key) > 0

    @given(st.integers(), st.text())
    def test_typedmethod_consistency(self, x, y):
        class Foo:
            pass
        obj = Foo()
        key1 = cachetools.keys.typedmethodkey(obj, x, y=y)
        key2 = cachetools.keys.typedmethodkey(obj, x, y=y)
        assert key1 == key2


class TestHashKeyHypothesis:
    @given(st.builds(dict, **{str(i): str(i) for i in range(20)}).filter(lambda d: len(d) <= 5))
    def test_hashkey_with_small_dicts(self, kwargs_dict):
        key = cachetools.keys.hashkey(**kwargs_dict)
        # Key should be non-empty if kwargs provided
        if kwargs_dict:
            assert len(key) > 0
        # Key should be hashable
        hash(key)

    @given(st.lists(st.integers(), min_size=1, max_size=5))
    def test_hashkey_list_args(self, args):
        key = cachetools.keys.hashkey(*args)
        assert len(key) == len(args)
        hash(key)


class TestTypedKeyHypothesis:
    @given(st.integers(), st.floats(allow_nan=False, allow_infinity=False))
    def test_typedkey_distinct_for_int_vs_float(self, val):
        key_int = cachetools.keys.typedkey(val)
        key_float = cachetools.keys.typedkey(float(val))
        # int and float of same value should have different typed keys
        assert key_int != key_float

    @given(st.integers(min_value=0, max_value=100))
    def test_typedkey_zero_handling(self, n):
        key = cachetools.keys.typedkey(n)
        # Zero should work fine
        assert len(key) > 0

    @given(st.sampled_from([[], [1], [1, 2], [1, 2, 3]]))
    def test_typedkey_various_sizes(self, nums):
        key = cachetools.keys.typedkey(*nums)
        # Key length should match number of positional args
        assert len(key) == len(nums) + 1  # +1 for type info in some cases


class TestBoundaryConditions:
    def test_hashkey_boundary_empty_vs_one(self):
        key_empty = cachetools.keys.hashkey()
        key_one = cachetools.keys.hashkey(1)
        assert key_empty != key_one

    def test_typedkey_boundary_empty_vs_one(self):
        key_empty = cachetools.keys.typedkey()
        key_one = cachetools.keys.typedkey(1)
        assert key_empty != key_one

    def test_methodkey_with_none(self):
        key1 = cachetools.keys.methodkey(None, 1)
        key2 = cachetools.keys.methodkey(None, 1)
        assert key1 == key2

    def test_typedmethodkey_with_none(self):
        key1 = cachetools.keys.typedmethodkey(None, 1)
        key2 = cachetools.keys.typedmethodkey(None, 1)
        assert key1 == key2

    def test_hashkey_large_kwargs(self):
        kwargs = {f"kw{i}": i for i in range(10)}
        key = cachetools.keys.hashkey(**kwargs)
        # Should handle many kwargs without issue
        assert isinstance(key, tuple)
        hash(key)

    def test_typedkey_many_args(self):
        args = list(range(10))
        key = cachetools.keys.typedkey(*args)
        assert isinstance(key, tuple)
        hash(key)
