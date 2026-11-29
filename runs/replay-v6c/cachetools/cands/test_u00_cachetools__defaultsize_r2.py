"""Tests for cachetools._DefaultSize focusing on risk points and boundary conditions."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from cachetools import _DefaultSize


class ReferenceDict:
    """Reference model that behaves like a dict with size 1 values."""
    def __init__(self):
        self._data = {}

    def __getitem__(self, key):
        return 1

    def __setitem__(self, key, value):
        assert value == 1

    def pop(self, key, default=None):
        return self._data.pop(key, default)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def clear(self):
        self._data.clear()

    def copy(self):
        r = ReferenceDict()
        r._data.update(self._data)
        return r


def test_setitem_value_not_one_raises_explicit():
    """Test that setitem with value != 1 raises AssertionError."""
    cache = _DefaultSize()
    with pytest.raises(AssertionError):
        cache["key"] = 0


def test_setitem_value_one_succeeds_explicit():
    """Test that setitem with value == 1 succeeds."""
    cache = _DefaultSize()
    cache["key"] = 1
    assert cache["key"] == 1


def test_getitem_returns_one_any_key():
    """Test that getitem returns 1 for any key."""
    cache = _DefaultSize()
    assert cache[None] == 1
    assert cache[""] == 1
    assert cache[42] == 1


def test_pop_with_default_returns_one():
    """Test that pop with default returns 1 when key exists (per documented behavior)."""
    cache = _DefaultSize()
    cache["key"] = 1
    result = cache.pop("key")
    assert result == 1


def test_pop_with_missing_default_returns_one():
    """Test that pop with missing key and default returns the default."""
    cache = _DefaultSize()
    sentinel = object()
    result = cache.pop("nonexistent", sentinel)
    assert result is sentinel


def test_pop_without_default_on_existing_key():
    """Test that pop without default works on existing keys."""
    cache = _DefaultSize()
    cache["key"] = 1
    result = cache.pop("key")
    assert result == 1


def test_pop_without_default_on_missing_key():
    """Test that pop without default raises KeyError on missing key."""
    cache = _DefaultSize()
    with pytest.raises(KeyError):
        cache.pop("missing")


def test_contains_agrees_with_getitem():
    """Test that 'in' operator agrees with getitem availability."""
    cache = _DefaultSize()
    
    # Check consistency for non-existent key
    assert ("test" not in cache) == True
    
    # Set an item by using a valid value
    cache["test"] = 1
    
    # Check consistency after setting
    assert ("test" in cache) == True
    assert ("other" not in cache) == True
    
    # Try accessing non-existent key should raise
    with pytest.raises(KeyError):
        cache["other"]


def test_len_after_operations():
    """Test that len(cache) reflects actual stored items."""
    cache = _DefaultSize()
    
    # After clear, len should be 0
    assert len(cache) == 0
    
    # Add one item
    cache["a"] = 1
    assert len(cache) == 1
    
    # Remove it
    del cache["a"]
    assert len(cache) == 0


def test_clear_resets_state():
    """Test that clear() resets all state."""
    cache = _DefaultSize()
    cache["key"] = 1
    cache.clear()
    
    assert len(cache) == 0
    with pytest.raises(KeyError):
        cache["key"]


@given(st.lists(st.integers(), max_size=10))
def test_model_based_sequence_random_ints(keys):
    """Model-based test with random integer keys."""
    ref = ReferenceDict()
    cache = _DefaultSize()
    
    for k in keys:
        if ref._data:  # Only set if there's something to set
            ref[k] = 1
            cache[k] = 1
    
    for k in keys:
        if k in ref:
            assert cache[k] == 1
        else:
            with pytest.raises(KeyError):
                cache[k]
        
        if k in ref:
            assert cache.pop(k) == 1
    
    # Both should be empty now
    assert len(ref) == 0
    assert len(cache) == 0


@given(st.lists(st.text(), max_size=5))
def test_model_based_sequence_strings(keys):
    """Model-based test with random string keys."""
    ref = ReferenceDict()
    cache = _DefaultSize()
    
    for k in keys:
        if ref._data:
            ref[k] = 1
            cache[k] = 1
    
    for k in keys:
        if k in ref:
            assert cache[k] == 1
        else:
            with pytest.raises(KeyError):
                cache[k]
        
        if k in ref:
            assert cache.pop(k) == 1
    
    assert len(ref) == 0
    assert len(cache) == 0