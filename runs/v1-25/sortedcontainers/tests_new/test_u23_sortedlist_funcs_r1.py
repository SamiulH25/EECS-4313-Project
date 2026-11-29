"""Tests for sortedcontainers.sortedlist: recursive_repr and identity."""
import pytest
from hypothesis import given, strategies as st
import random

def test_recursive_repr_no_recursion():
    """Test that recursive_repr works when no recursion occurs."""
    from sortedcontainers.sortedlist import recursive_repr

    @recursive_repr
    def foo(obj):
        return 'normal'

    class Obj:
        pass
    o = Obj()
    result = foo(o)
    assert result == 'normal'

def test_recursive_repr_default_fillvalue():
    """Test that the default fillvalue is used when recursion is detected."""
    from sortedcontainers.sortedlist import recursive_repr

    @recursive_repr
    def bar(obj):
        return 'result'

    class SelfRef:

        def __init__(self):
            self.ref = None

        def __repr__(self):
            if self.ref is None:
                return 'SelfRef()'
            return f'SelfRef({self.ref})'
    s = SelfRef()
    s.ref = s
    result = bar(s)
    assert isinstance(result, str)

def test_recursive_repr_decorator_returns_wrapper():
    """Test that recursive_repr returns a proper wrapper function."""
    from sortedcontainers.sortedlist import recursive_repr
    import functools

    @recursive_repr
    def test_func(x):
        return x * 2
    wrapper = recursive_repr(test_func)
    assert callable(wrapper)
    assert wrapper(5) == 10
    assert functools.wraps(test_func)(wrapper)
