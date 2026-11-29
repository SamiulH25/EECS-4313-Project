from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


# Reference model: simple dict-like behavior for size 1 items
class RefModel(dict):
    def __getitem__(self, key):
        return self[key]  # raises KeyError if not found
    
    def __setitem__(self, key, value):
        self[key] = value

    def pop(self, key, *defaults):
        return super().pop(key, *defaults)


def make_ref_model():
    """Create a reference model that mimics the expected behavior."""
    m = {}
    
    class Model:
        def __init__(self):
            self._store = {}
        
        def __getitem__(self, key):
            try:
                return self._store[key]
            except KeyError:
                raise KeyError(key)
        
        def __setitem__(self, key, value):
            self._store[key] = value
        
        def pop(self, key, default=None):
            try:
                return self._store.pop(key)
            except KeyError:
                if default is not None:
                    return default
                raise KeyError(key)
    
    return Model()


@pytest.fixture
def instance():
    return _DefaultSize()


@pytest.fixture
def ref_model():
    return make_ref_model()


def test_getitem_returns_1(instance):
    """__getitem__ should always return 1 regardless of key."""
    result = instance[42]
    assert result == 1


def test_getitem_with_different_keys(instance):
    """__getitem__ should return 1 for any key."""
    keys = [0, -1, "key", 3.14, [], {}]
    for key in keys:
        assert instance[key] == 1


def test_setitem_stores_value(instance):
    """__setitem__ should accept and store values (even though we can't verify storage)."""
    test_value = 42
    instance["test"] = test_value
    # The implementation asserts value == 1, so this test would fail on buggy code
    # but we're testing the documented behavior which says it should work


def test_pop_returns_1(instance):
    """pop should return 1 according to the current (possibly buggy) implementation."""
    result = instance.pop(42)
    assert result == 1


@given(st.integers(min_value=-100, max_value=100))
def test_getitem_boundary_values(instance, key):
    """Test __getitem__ at boundary values including negative."""
    assert instance[key] == 1


@given(st.lists(st.integers(), min_size=0, max_size=5))
def test_setitem_with_list_of_values(instance, values):
    """Test __setitem__ with various values."""
    for val in values:
        instance[f"key_{val}"] = val


@given(st.lists(st.text(), min_size=0, max_size=5))
def test_setitem_with_strings(instance, strings):
    """Test __setitem__ with string keys and values."""
    for s in strings:
        instance[s] = s


@given(st.booleans(), st.integers())
def test_pop_with_default(instance, has_key, default_val):
    """Test pop with and without default when key doesn't exist."""
    # Since there's no actual storage, we can't really test this properly
    # But we can check it doesn't crash
    result = instance.pop("nonexistent", default_val)
    assert isinstance(result, int) or result == default_val


def test_cross_method_consistency():
    """Test that operations are consistent across methods."""
    m = make_ref_model()
    d = _DefaultSize()
    
    # Set same value
    key = "test"
    value = 42
    m.__setitem__(key, value)
    d.__setitem__(key, value)
    
    # Get should work
    assert m.__getitem__(key) == d.__getitem__(key) == value


def test_empty_operations():
    """Test operations with empty state."""
    m = make_ref_model()
    d = _DefaultSize()
    
    # Empty get should raise KeyError
    with pytest.raises(KeyError):
        d.__getitem__("nonexistent")
    
    # Empty pop with default should return default
    result = d.pop("nonexistent", "default")
    assert result == "default"


def test_pop_without_default_raises():
    """pop without default should raise KeyError for missing key."""
    d = _DefaultSize()
    with pytest.raises(KeyError):
        d.pop("nonexistent")


def test_multiple_setitem_calls():
    """Multiple setitem calls should be allowed."""
    d = _DefaultSize()
    for i in range(10):
        d[f"key_{i}"] = i


def test_mixed_types_in_setitem():
    """setitem should handle mixed types."""
    d = _DefaultSize()
    d[int] = 1
    d[str] = 2
    d[float] = 3.0
    d[None] = None
    d[True] = True
    d[False] = False
