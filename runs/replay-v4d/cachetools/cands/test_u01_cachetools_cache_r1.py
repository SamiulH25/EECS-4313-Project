"""Tests for cachetools.Cache to expose injected bugs at risk points."""
from cachetools import Cache
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict


class ReferenceCache:
    """Reference implementation of a simple cache with size tracking."""
    
    def __init__(self, maxsize, getsizeof=None):
        self._data = OrderedDict()
        self._maxsize = maxsize
        self._currsize = 0
        self._getsizeof = getsizeof or (lambda v: 1)
    
    def __getitem__(self, key):
        return self._data[key]
    
    def __setitem__(self, key, value):
        size = self._getsizeof(value)
        if size > self._maxsize:
            raise ValueError("value too large")
        
        # Evict items until there's room
        while self._currsize + size > self._maxsize:
            self._data.popitem(last=False)
            self._currsize -= self._getsizeof(self._data[0])
            del self._data[0]
        
        if key in self._data:
            old_size = self._getsizeof(self._data[key])
            self._currsize -= old_size
        else:
            old_size = 0
        
        self._data[key] = value
        self._currsize += size
    
    def __delitem__(self, key):
        size = self._getsizeof(self._data[key])
        del self._data[key]
        self._currsize -= size
    
    def __contains__(self, key):
        return key in self._data
    
    def __iter__(self):
        return iter(self._data)
    
    def __len__(self):
        return len(self._data)
    
    @property
    def currsize(self):
        return self._currsize
    
    @property
    def maxsize(self):
        return self._maxsize
    
    def get(self, key, default=None):
        if key in self:
            return self[key]
        return default
    
    def pop(self, key, default=__marker):
        from collections import namedtuple
        marker = object()
        if key in self:
            value = self[key]
            del self[key]
            return value
        elif default is marker:
            raise KeyError(key)
        else:
            return default


_marker = object()


def test_init_with_default_getsizeof():
    """Test that Cache initializes correctly with default getsizeof."""
    c = Cache(maxsize=5)
    assert c.maxsize == 5
    assert c.currsize == 0
    assert c.getsizeof("anything") == 1


def test_init_with_custom_getsizeof():
    """Test that Cache initializes correctly with custom getsizeof."""
    def my_getsizeof(v):
        return len(str(v))
    
    c = Cache(maxsize=10, getsizeof=my_getsizeof)
    assert c.maxsize == 10
    assert c.currsize == 0
    assert c.getsizeof("hello") == 5
    assert c.getsizeof("") == 0


def test_setitem_updates_currsize_on_new_key():
    """Test that currsize increases correctly when adding new keys."""
    c = Cache(maxsize=100)
    c["a"] = "value_a"
    assert c.currsize == 1
    assert "a" in c
    assert c["a"] == "value_a"


def test_setitem_updates_currsize_on_existing_key_same_size():
    """Test that currsize stays same when updating existing key with same size."""
    c = Cache(maxsize=100)
    c["a"] = "value_a"
    assert c.currsize == 1
    c["a"] = "new_value_a"  # Same size
    assert c.currsize == 1


def test_setitem_updates_currsize_on_existing_key_larger_size():
    """Test that currsize increases correctly when expanding an item."""
    c = Cache(maxsize=100)
    c["a"] = "small"  # size 1
    assert c.currsize == 1
    c["a"] = "much_bigger_value"  # size 19
    assert c.currsize == 19


def test_setitem_updates_currsize_on_existing_key_smaller_size():
    """Test that currsize decreases correctly when shrinking an item."""
    c = Cache(maxsize=100)
    c["a"] = "much_bigger_value"  # size 19
    assert c.currsize == 19
    c["a"] = "small"  # size 5
    assert c.currsize == 5


def test_setitem_raises_on_value_too_large():
    """Test that setitem raises ValueError when value exceeds maxsize."""
    c = Cache(maxsize=5)
    with pytest.raises(ValueError, match="value too large"):
        c["key"] = "this_is_way_too_long"


def test_setitem_evicts_when_full():
    """Test that items are evicted when cache is full."""
    c = Cache(maxsize=2)
    c["a"] = 1
    c["b"] = 2
    assert len(c) == 2
    # Add another item, should evict 'a' (FIFO behavior for base Cache)
    c["c"] = 3
    assert len(c) == 2
    assert "a" not in c
    assert "b" in c
    assert "c" in c


def test_setitem_does_not_evict_when_under_maxsize():
    """Test that no eviction happens when cache is not full."""
    c = Cache(maxsize=10)
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3
    assert len(c) == 3
    assert "a" in c
    assert "b" in c
    assert "c" in c


def test_delitem_decreases_currsize():
    """Test that currsize decreases correctly when deleting keys."""
    c = Cache(maxsize=100)
    c["a"] = "big_value_here"  # size 14
    assert c.currsize == 14
    del c["a"]
    assert c.currsize == 0
    assert "a" not in c


def test_delitem_from_empty_cache_raises():
    """Test that deleting non-existent key raises KeyError."""
    c = Cache(maxsize=10)
    with pytest.raises(KeyError):
        del c["nonexistent"]


def test_contains_returns_false_for_missing_key():
    """Test that __contains__ returns False for missing keys."""
    c = Cache(maxsize=10)
    assert "missing" not in c
    c["exists"] = 1
    assert "exists" in c


def test_get_returns_default_for_missing_key():
    """Test that get returns default for missing keys."""
    c = Cache(maxsize=10)
    result = c.get("missing", "default_value")
    assert result == "default_value"
    
    c["exists"] = 1
    result = c.get("missing", "default_value")
    assert result == "default_value"
    
    result = c.get("exists")
    assert result == 1


def test_pop_with_default_for_missing_key():
    """Test that pop returns default for missing keys."""
    c = Cache(maxsize=10)
    result = c.pop("missing", "default_value")
    assert result == "default_value"
    assert len(c) == 0


def test_pop_without_default_for_missing_key():
    """Test that pop raises KeyError for missing keys without default."""
    c = Cache(maxsize=10)
    with pytest.raises(KeyError):
        c.pop("missing")


def test_pop_with_default_removes_existing_key():
    """Test that pop removes the key even when using default."""
    c = Cache(maxsize=10)
    c["key"] = 1
    result = c.pop("key", "default")
    assert result == 1
    assert "key" not in c


def test_setdefault_with_existing_key():
    """Test that setdefault returns existing value without changing it."""
    c = Cache(maxsize=10)
    c["key"] = 1
    result = c.setdefault("key", "default")
    assert result == 1
    assert c["key"] == 1


def test_setdefault_with_missing_key():
    """Test that setdefault inserts and returns default for missing key."""
    c = Cache(maxsize=10)
    result = c.setdefault("missing", "default_value")
    assert result == "default_value"
    assert "missing" in c
    assert c["missing"] == "default_value"


def test_repr_shows_correct_info():
    """Test that repr shows correct class name, data, maxsize, and currsize."""
    c = Cache(maxsize=5)
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3
    repr_str = repr(c)
    assert "Cache" in repr_str
    assert "maxsize=5" in repr_str
    assert "currsize=3" in repr_str
    assert "a" in repr_str
    assert "b" in repr_str
    assert "c" in repr_str


def test_iter_returns_keys():
    """Test that iteration returns keys."""
    c = Cache(maxsize=10)
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3
    keys = list(c)
    assert sorted(keys) == ["a", "b", "c"]


def test_len_returns_number_of_items():
    """Test that len returns number of items."""
    c = Cache(maxsize=10)
    assert len(c) == 0
    c["a"] = 1
    assert len(c) == 1
    c["b"] = 2
    assert len(c) == 2
    del c["a"]
    assert len(c) == 1


@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=0, max_size=30))
def test_cache_vs_reference_random_operations(seq_ints):
    """Differential test: compare Cache against reference implementation."""
    c = Cache(maxsize=20)
    ref = ReferenceCache(maxsize=20)
    
    for val in seq_ints:
        c[val] = val * 2
        ref[val] = val * 2
    
    # Check all keys are present and have correct values
    for key in c:
        assert key in ref
        assert c[key] == ref[key]
    
    # Check sizes match
    assert c.currsize == ref.currsize
    assert len(c) == len(ref)


@given(st.lists(st.booleans(), min_size=0, max_size=20))
def test_cache_contains_consistency(bool_seq):
    """Metamorphic test: check consistency of __contains__ across operations."""
    c = Cache(maxsize=10)
    
    for i, val in enumerate(bool_seq):
        if val:
            c[i] = 1
        else:
            if i in c:
                del c[i]
    
    # Verify __contains__ matches __iter__ and __len__
    keys_list = list(c)
    for key in keys_list:
        assert key in c, f"Key {key} in list but not in contains"
        assert c.get(key) is not None, f"Key {key} in contains but get returns None"
    
    assert len(keys_list) == len(c)


def test_boundary_maxsize_exact_fit():
    """Test boundary case where cache exactly fits."""
    c = Cache(maxsize=1)
    c["a"] = 1
    assert len(c) == 1
    assert c.currsize == 1
    
    # Adding one more should evict
    c["b"] = 2
    assert len(c) == 1
    assert "a" not in c
    assert "b" in c


def test_multiple_setitem_calls_cumulative_size():
    """Test that multiple setitem calls accumulate size correctly."""
    c = Cache(maxsize=100)
    c["a"] = 1   # size 1, total 1
    c["b"] = 2   # size 1, total 2
    c["c"] = 3   # size 1, total 3
    
    assert c.currsize == 3
    assert len(c) == 3
    
    # Update 'a' to larger value
    c["a"] = "much_larger"  # size 13
    assert c.currsize == 16  # 13 + 1 + 2
    assert len(c) == 3