"""Tests for cachetools._DefaultSize to expose injected bugs."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


class DictModel:
    """Reference model: a normal dict that stores values correctly."""
    def __init__(self):
        self._data = {}

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value

    def pop(self, key, default=None):
        return self._data.pop(key, default)


class ListModel:
    """Reference model: a list where items are stored in order and popped from end."""
    def __init__(self):
        self._items = []

    def __getitem__(self, key):
        return self._items[key]

    def __setitem__(self, key, value):
        if isinstance(key, int):
            # For integer keys, treat as index
            if key >= len(self._items):
                raise IndexError("index out of range")
            self._items[key] = value
        else:
            # For non-integer keys, append at end
            self._items.append(value)

    def pop(self, key=-1, default=None):
        if isinstance(key, int):
            return self._items.pop(key, default)
        else:
            # For non-integer keys, find last occurrence and remove it
            try:
                idx = self._items.index(key)
                return self._items.pop(idx)
            except ValueError:
                return default


@pytest.mark.parametrize("key", [0, 1, "a", "key", None])
def test_getitem_returns_one(key):
    """Test that __getitem__ always returns 1 regardless of key type."""
    cache = _DefaultSize()
    assert cache[key] == 1


@pytest.mark.parametrize("value", [1, 2, 3, 0, -1, "a", [], {}, None])
def test_setitem_asserts_value_equals_one(value):
    """Test that __setitem__ asserts value equals 1. Should raise AssertionError for other values."""
    cache = _DefaultSize()
    if value != 1:
        with pytest.raises(AssertionError):
            cache[value] = value
    else:
        cache[value] = value


def test_pop_returns_one():
    """Test that pop always returns 1."""
    cache = _DefaultSize()
    result = cache.pop("any_key")
    assert result == 1


@given(st.integers(), st.booleans())
def test_cross_method_consistency_int_keys(d, b):
    """Cross-method consistency: getitem should return 1, setitem accepts only 1, pop returns 1."""
    cache = _DefaultSize()
    
    # Test getitem
    assert cache[d] == 1
    
    # Test setitem with valid value
    cache[d] = 1
    
    # Test setitem with invalid value should fail
    try:
        cache[d] = d  # This will trigger assertion if d != 1
        # If no error, check we can still get 1
        assert cache[d] == 1
    except AssertionError:
        pass  # Expected for non-1 values
    
    # Test pop
    result = cache.pop(d)
    assert result == 1


@given(st.lists(st.integers(), min_size=0, max_size=5))
def test_multiple_operations_sequence(seq):
    """Sequence of operations on the cache."""
    cache = _DefaultSize()
    
    for i in seq:
        # Try setting (may fail if not 1)
        try:
            cache[i] = 1
        except AssertionError:
            pass
        
        # Get should always work
        assert cache[i] == 1
        
        # Pop should always work
        result = cache.pop(i)
        assert result == 1


@given(st.text(), st.integers(min_value=-5, max_value=5))
def test_mixed_types_and_indices(text, idx):
    """Mixed types including negative indices for comparison."""
    cache = _DefaultSize()
    
    # Set with string key
    cache[text] = 1
    assert cache[text] == 1
    
    # Try to access with different types
    assert cache["different"] == 1
    
    # Pop with various keys
    result = cache.pop(text)
    assert result == 1
    
    result = cache.pop(idx)
    assert result == 1


def test_empty_cache_operations():
    """Operations on an empty cache should work as documented."""
    cache = _DefaultSize()
    
    # Get from empty cache
    assert cache["nonexistent"] == 1
    
    # Pop from empty cache
    result = cache.pop("anything", "default")
    assert result == "default"
    
    # Pop without default should raise KeyError
    with pytest.raises(KeyError):
        cache.pop("anything")


def test_setitem_with_different_values():
    """Test setitem behavior with various value types."""
    cache = _DefaultSize()
    
    # Valid value
    cache["valid"] = 1
    assert cache["valid"] == 1
    
    # Invalid values should cause assertion
    invalid_values = [2, 0, -1, "string", [], {}, None, True]
    for val in invalid_values:
        with pytest.raises(AssertionError):
            cache["invalid"] = val


def test_getitem_with_boundary_keys():
    """Test getitem with boundary key types."""
    cache = _DefaultSize()
    
    # Various key types
    assert cache[0] == 1
    assert cache[-1] == 1
    assert cache[""] == 1
    assert cache[None] == 1
    assert cache[True] == 1
    assert cache[False] == 1
    assert cache[42.0] == 1


def test_pop_with_default_vs_without():
    """Test pop with and without default argument."""
    cache = _DefaultSize()
    
    # With default
    result = cache.pop("missing", "my_default")
    assert result == "my_default"
    
    # Without default should raise
    with pytest.raises(KeyError):
        cache.pop("missing")


def test_setitem_then_getitem_consistency():
    """After setitem, getitem should return consistent value."""
    cache = _DefaultSize()
    
    # Only setitem with value 1 is allowed
    cache["test"] = 1
    assert cache["test"] == 1
    
    # Trying to set anything else fails
    with pytest.raises(AssertionError):
        cache["test"] = 999
    
    # After valid set, get returns 1
    assert cache["test"] == 1


def test_pop_removes_from_cache_semantics():
    """Pop should conceptually remove the item (even though our impl returns 1)."""
    cache = _DefaultSize()
    
    # Set and get
    cache["key"] = 1
    assert cache["key"] == 1
    
    # Pop
    result = cache.pop("key")
    assert result == 1
    
    # After pop, next set should still work (cache doesn't track state)
    cache["key"] = 1
    assert cache["key"] == 1


def test_many_operations_stress():
    """Stress test with many operations."""
    cache = _DefaultSize()
    
    for i in range(100):
        cache[f"key_{i}"] = 1
        assert cache[f"key_{i}"] == 1
        result = cache.pop(f"key_{i}")
        assert result == 1
    
    # All should be back to initial state
    assert cache["new_key"] == 1
