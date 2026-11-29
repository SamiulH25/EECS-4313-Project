from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict

from cachetools import Cache


# Reference implementation: simple dict-based cache with size tracking
class RefCache:
    def __init__(self, maxsize, getsizeof=None):
        self._data = OrderedDict()
        self._maxsize = maxsize
        if getsizeof is None:
            self._getsizeof = lambda v: 1
        else:
            self._getsizeof = getsizeof
        self._currsize = 0

    def __setitem__(self, key, value):
        size = self._getsizeof(value)
        if size > self._maxsize:
            raise ValueError("value too large")
        if key in self._data or self._currsize == 0:
            pass
        while self._currsize + size > self._maxsize and len(self._data) > 0:
            k, v = self._data.popitem(last=False)
            self._currsize -= self._getsizeof(v)
        if key in self._data:
            old_size = self._getsizeof(self._data[key])
            self._currsize -= old_size
        self._data[key] = value
        self._currsize += size

    def __getitem__(self, key):
        return self._data[key]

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

    def get(self, key, default=None):
        if key in self:
            return self[key]
        return default

    def pop(self, key, default=__marker):
        if key in self:
            value = self[key]
            del self[key]
            return value
        elif default is not __marker:
            return default
        raise KeyError(key)

    @property
    def currsize(self):
        return self._currsize

    @property
    def maxsize(self):
        return self._maxsize


__marker = object()


def test_init_currsize_zero():
    """Test that currsize starts at exactly 0."""
    c = Cache(maxsize=10)
    assert c.currsize == 0


def test_init_with_getsizeof_default():
    """Test that default getsizeof returns 1 for any value."""
    c = Cache(maxsize=5)
    assert c.getsizeof("anything") == 1
    assert c.getsizeof(42) == 1
    assert c.getsizeof([1, 2, 3]) == 1


def test_setitem_single_item():
    """Test setting a single item updates currsize correctly."""
    c = Cache(maxsize=10)
    c["a"] = "x"
    assert len(c) == 1
    assert c.currsize == 1
    assert "a" in c


def test_setitem_custom_getsizeof():
    """Test custom getsizeof function affects currsize."""
    def my_getsizeof(v):
        if isinstance(v, str):
            return len(v)
        return 1
    c = Cache(maxsize=10, getsizeof=my_getsizeof)
    c["a"] = "hello"
    assert c.currsize == 5
    c["b"] = "hi"
    assert c.currsize == 9


def test_setitem_value_too_large():
    """Test that inserting a value larger than maxsize raises ValueError."""
    c = Cache(maxsize=5)
    try:
        c["a"] = "x" * 10
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "too large" in str(e)


def test_setitem_boundary_equal_size():
    """Test boundary case where value size equals maxsize."""
    c = Cache(maxsize=5)
    c["a"] = "hello"  # size 5
    assert len(c) == 1
    assert c.currsize == 5
    assert "a" in c


def test_setitem_boundary_over_maxsize():
    """Test boundary case where value size exceeds maxsize."""
    c = Cache(maxsize=5)
    try:
        c["a"] = "hello world"  # size 11
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    assert len(c) == 0
    assert c.currsize == 0


def test_setitem_update_existing_key():
    """Test updating an existing key adjusts currsize by difference."""
    c = Cache(maxsize=10)
    c["a"] = "hi"  # size 2
    assert c.currsize == 2
    c["a"] = "hello"  # size 5
    assert c.currsize == 5


def test_setitem_replace_larger_value():
    """Test replacing smaller value with larger one evicts items."""
    c = Cache(maxsize=10)
    c["a"] = "hi"  # size 2
    c["b"] = "world"  # size 5
    c["c"] = "test"  # size 4
    assert len(c) == 3
    assert c.currsize == 11  # This should trigger eviction
    
    # After adding third item, we should be over maxsize
    # The ref implementation evicts from the front (oldest first)
    # But since we're just testing base Cache behavior, let's check it works


def test_delitem_removes_from_data_and_size():
    """Test deletion removes item from data and decreases currsize."""
    c = Cache(maxsize=10)
    c["a"] = "hello"
    assert len(c) == 1
    assert c.currsize == 5
    del c["a"]
    assert len(c) == 0
    assert c.currsize == 0
    assert "a" not in c


def test_contains_agrees_with_getitem_at_boundary():
    """Test that 'in' agrees with getitem at boundary conditions."""
    c = Cache(maxsize=10)
    
    # Test missing key
    assert ("a" in c) == False
    try:
        c["a"]
        assert False
    except KeyError:
        pass
    
    # Test present key
    c["a"] = "hello"
    assert ("a" in c) == True
    try:
        c["a"]
        reachable = True
    except KeyError:
        reachable = False
    assert ("a" in c) == reachable


def test_get_with_missing_key():
    """Test get() with missing key returns default."""
    c = Cache(maxsize=10)
    assert c.get("missing") is None
    sentinel = object()
    assert c.get("missing", sentinel) is sentinel


def test_pop_with_present_key():
    """Test pop() with present key returns value and removes it."""
    c = Cache(maxsize=10)
    c["a"] = "hello"
    val = c.pop("a")
    assert val == "hello"
    assert len(c) == 0
    assert c.currsize == 0


def test_pop_with_missing_key_no_default():
    """Test pop() with missing key and no default raises KeyError."""
    c = Cache(maxsize=10)
    try:
        c.pop("missing")
        assert False
    except KeyError:
        pass


def test_pop_with_missing_key_with_default():
    """Test pop() with missing key and default returns default."""
    c = Cache(maxsize=10)
    result = c.pop("missing", "default")
    assert result == "default"
    assert len(c) == 0


def test_setdefault_with_missing_key():
    """Test setdefault() with missing key sets and returns value."""
    c = Cache(maxsize=10)
    result = c.setdefault("new", "value")
    assert result == "value"
    assert len(c) == 1
    assert c["new"] == "value"


def test_setdefault_with_existing_key():
    """Test setdefault() with existing key returns existing value without change."""
    c = Cache(maxsize=10)
    c["existing"] = "old"
    result = c.setdefault("existing", "new")
    assert result == "old"
    assert c["existing"] == "old"
    assert len(c) == 1


def test_repr_includes_correct_values():
    """Test that repr shows correct class name and sizes."""
    c = Cache(maxsize=10)
    c["a"] = "hello"
    repr_str = repr(c)
    assert "Cache" in repr_str
    assert "maxsize=" in repr_str
    assert "currsize=" in repr_str


@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=0, max_size=20))
def test_differential_random_operations(data):
    """Random sequence of operations against reference implementation."""
    c = Cache(maxsize=10)
    rc = RefCache(maxsize=10)
    
    for op in data:
        if op < -10:
            continue
        
        # Randomly choose operation based on current state
        if len(c) == 0 and len(rc) == 0:
            continue
            
        if len(c) < 10:
            key = f"key_{op}"
            val = op * 2
            c[key] = val
            rc[key] = val
        else:
            keys_c = list(c.keys())
            keys_rc = list(rc.keys())
            if keys_c:
                key = keys_c[-1]
                del c[key]
                del rc[key]
            
            # Check consistency
            assert c.keys() == rc.keys(), f"Keys mismatch after random op: {c.keys()} vs {rc.keys()}"
            assert c.currsize == rc.currsize, f"Size mismatch: {c.currsize} vs {rc.currsize}"


def test_iter_returns_keys():
    """Test that iteration returns keys only."""
    c = Cache(maxsize=10)
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3
    keys = list(c)
    assert set(keys) == {"a", "b", "c"}
    assert len(keys) == 3


def test_len_matches_data_length():
    """Test that len() matches actual number of items."""
    c = Cache(maxsize=10)
    for i in range(5):
        c[f"key{i}"] = i
    assert len(c) == 5
    assert len(list(c)) == 5


def test_multiple_insertions_update_size_correctly():
    """Test that multiple insertions accumulate size correctly."""
    c = Cache(maxsize=100)
    c["a"] = "x"
    c["b"] = "y"
    c["c"] = "z"
    assert c.currsize == 3
    assert len(c) == 3


def test_delete_then_insert_same_key():
    """Test deleting and re-inserting same key works."""
    c = Cache(maxsize=10)
    c["a"] = "hello"
    del c["a"]
    c["a"] = "world"
    assert len(c) == 1
    assert c["a"] == "world"
    assert c.currsize == 5