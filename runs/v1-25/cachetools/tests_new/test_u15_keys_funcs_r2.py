import pytest
from hypothesis import given, strategies as st
import cachetools.keys

def _kwmark():
    """Reference implementation for keyword marker."""
    return object()

class ReferenceHashkey:

    @staticmethod
    def hashkey(*args, **kwargs):
        if kwargs:
            items = sorted(kwargs.items())
            combined = []
            for item in items:
                combined.append(item[0])
                combined.append(item[1])
            marker = _kwmark()
            result = tuple(combined) + (marker,)
            return tuple(args) + result
        else:
            return tuple(args)

class ReferenceTypedKey:

    @staticmethod
    def typedkey(*args, **kwargs):
        base_key = ReferenceHashkey.hashkey(*args, **kwargs)
        type_info = tuple((type(v) for v in args))
        type_kwargs = tuple((type(v) for _, v in sorted(kwargs.items())))
        return base_key + type_info + type_kwargs

class TestHashkeyKwargsSumBoundary:
    """Test that kwargs handling uses correct operator and count."""

    def test_single_kwarg(self):
        """Single keyword argument should be included exactly once."""
        h = cachetools.keys.hashkey(1, b=2)
        expected = ReferenceHashkey.hashkey(1, b=2)
        assert h == expected

class TestTypedKeyWithKwargsTypes:
    """Test that typedkey handles kwargs types correctly."""

    def test_kwargs_types_included(self):
        """Keyword argument types should be included in typed key."""
        t1 = cachetools.keys.typedkey(x=1, y='hello')
        expected = ReferenceTypedKey.typedkey(x=1, y='hello')
        assert t1 == expected

    def test_kwargs_with_positional(self):
        """Positional and keyword types both counted."""
        t1 = cachetools.keys.typedkey(1, x=2.0, y='three')
        expected = ReferenceTypedKey.typedkey(1, x=2.0, y='three')
        assert t1 == expected

class TestTypedKeyBoundaryEmpty:
    """Test boundary conditions for typedkey."""

    def test_typedkey_empty_all(self):
        """typedkey with nothing should produce minimal valid key."""
        t = cachetools.keys.typedkey()
        assert isinstance(t, tuple)
        assert len(t) > 0
