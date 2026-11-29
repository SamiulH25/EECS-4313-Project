from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import Cache


class ReferenceCache:
    """Reference implementation for testing Cache behavior."""
    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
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
        if key not in self._data or self._size.get(key, 0) < size:
            while self._currsize + size > self._maxsize:
                k, v = self._data.popitem()
                self._currsize -= self._size[k]
        diffsize = size - self._size.get(key, 0) if key in self._size else size
        self._data[key] = value
        self._size[key] = size
        self._currsize += diffsize

    def __getitem__(self, key):
        return self._data[key]

    def __delitem__(self, key):
        size = self._size.pop(key)
        del self._data[key]
        self._currsize -= size

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __repr__(self):
        return f"ReferenceCache({self._data!r}, maxsize={self._maxsize!r}, currsize={self._currsize!r})"

    @property
    def maxsize(self):
        return self._maxsize

    @property
    def currsize(self):
        return self._currsize


# Test 1: Check init with default getsizeof and currsize starts at 0
def test_init_default_getsizeof_currsize_zero():
    c = Cache(maxsize=10)
    assert c.currsize == 0, "currsize should be 0 after init with default getsizeof"


# Test 2: Check init with custom getsizeof and currsize starts at 0
def test_init_custom_getsizeof_currsize_zero():
    def custom_size(v):
        return len(str(v))
    c = Cache(maxsize=10, getsizeof=custom_size)
    assert c.currsize == 0, "currsize should be 0 after init with custom getsizeof"


# Test 3: Check setitem with size equal to maxsize (boundary case)
def test_setitem_size_equal_maxsize():
    c = Cache(maxsize=5)
    c["a"] = "x"  # size 1
    c["b"] = "y"  # size 1
    c["c"] = "z"  # size 1
    c["d"] = "w"  # size 1
    c["e"] = "v"  # size 1
    assert c.currsize == 5, "Should be able to add item when total size equals maxsize"
    assert len(c) == 5


# Test 4: Check setitem with size greater than maxsize raises ValueError
def test_setitem_size_greater_than_maxsize():
    c = Cache(maxsize=5)
    try:
        c["huge"] = "x" * 100
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


# Test 5: Check popitem removes least recently used first (LRU behavior in base class uses dict order)
def test_popitem_removes_last_inserted():
    c = Cache(maxsize=2)
    c[1] = "a"
    c[2] = "b"
    c[3] = "c"  # Should evict key 1 (LRU)
    assert 1 not in c
    assert 2 in c
    assert 3 in c


# Test 6: Check __contains__ agrees with __getitem__ at boundary
def test_contains_agrees_with_getitem():
    c = Cache(maxsize=10)
    keys_to_test = [i for i in range(10)]
    for k in keys_to_test:
        c[k] = "value"
    for k in keys_to_test:
        try:
            c[k]
            reachable = True
        except KeyError:
            reachable = False
        assert (k in c) == reachable, f"Mismatch for key {k}"


# Test 7: Check __delitem__ correctly updates currsize
def test_delitem_updates_currsize():
    c = Cache(maxsize=10)
    c["a"] = "x" * 100  # size 100
    c["b"] = "y"
    assert c.currsize == 101
    del c["a"]
    assert c.currsize == 1, f"Expected currsize 1, got {c.currsize}"


# Test 8: Check setdefault does not call __missing__ for missing keys
def test_setdefault_does_not_call_missing():
    c = Cache(maxsize=10)
    missing_called = []

    def mock_missing(key):
        missing_called.append(key)
        raise KeyError(key)

    c.__missing__ = mock_missing
    result = c.setdefault("new_key", "default_value")
    assert result == "default_value"
    assert len(missing_called) == 0, "__missing__ should not be called by setdefault"


# Test 9: Check get returns default when key not present
def test_get_returns_default_when_missing():
    c = Cache(maxsize=10)
    sentinel = object()
    result = c.get("nonexistent", sentinel)
    assert result is sentinel


# Test 10: Check pop with explicit default returns default when missing
def test_pop_with_explicit_default():
    c = Cache(maxsize=10)
    result = c.pop("nonexistent", "my_default")
    assert result == "my_default"


# Test 11: Check repr shows correct currsize
def test_repr_shows_correct_currsize():
    c = Cache(maxsize=10)
    c["a"] = "x"
    c["b"] = "y"
    repr_str = repr(c)
    assert "currsize=" in repr_str
    assert "2" in repr_str  # Should show 2 items


# Test 12: Differential test with random operations
@given(st.lists(st.integers(min_value=-100, max_value=100), min_size=0, max_size=30))
def test_differential_random_operations(cache_input):
    ref = ReferenceCache(maxsize=10)
    c = Cache(maxsize=10)
    
    for val in cache_input:
        try:
            ref[val] = val * 2
            c[val] = val * 2
        except ValueError:
            pass
    
    # Check all keys agree
    for k in list(ref.keys()):
        assert k in c, f"Key {k} missing from cache"
        assert c[k] == ref[k], f"Value mismatch for key {k}: {c[k]} != {ref[k]}"
        assert c.currsize == ref.currsize, f"currsize mismatch: {c.currsize} != {ref.currsize}"
    
    # Check eviction logic works similarly
    # Both caches should have same number of items after operations
    assert len(c) == len(ref), f"Length mismatch: {len(c)} != {len(ref)}"


# Test 13: Check multiple setitem calls update currsize correctly
def test_multiple_setitem_updates_currsize():
    c = Cache(maxsize=100)
    c["a"] = "x"
    c["b"] = "y"
    c["c"] = "z"
    assert c.currsize == 3, f"Expected currsize 3, got {c.currsize}"
    
    # Update existing key with same size
    c["a"] = "x_new"
    assert c.currsize == 3, f"Expected currsize 3 after update, got {c.currsize}"
    
    # Update with different size
    c["a"] = "much_longer_string"
    assert c.currsize == 4, f"Expected currsize 4, got {c.currsize}"


# Test 14: Check __iter__ and __len__ are consistent
def test_iter_len_consistency():
    c = Cache(maxsize=10)
    for i in range(100):
        c[f"key{i}"] = f"value{i}"
    
    items_list = list(c)
    assert len(items_list) == len(c), f"len() mismatch: {len(c)} != {len(items_list)}"
    assert len(items_list) == 100, f"Unexpected number of items: {len(items_list)}"
