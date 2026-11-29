from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import Cache, LRUCache


class RefCache:
    """Reference implementation using plain dict with size tracking."""
    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
        self._sizes = {}
        self._maxsize = maxsize
        self._currsize = 0
        self._getsizeof = getsizeof or (lambda x: 1)
    
    def __setitem__(self, key, value):
        old_size = self._sizes.get(key, 0)
        new_size = self._getsizeof(value)
        if new_size > self._maxsize:
            raise ValueError("value too large")
        
        # Evict if needed
        while self._currsize + new_size > self._maxsize:
            k, v = self._popitem()
        
        diff = new_size - old_size
        self._data[key] = value
        self._sizes[key] = new_size
        self._currsize += diff
    
    def __getitem__(self, key):
        return self._data[key]
    
    def __delitem__(self, key):
        del self._data[key]
        size = self._sizes.pop(key)
        self._currsize -= size
    
    def __contains__(self, key):
        return key in self._data
    
    def popitem(self):
        if not self._data:
            raise KeyError("cache is empty")
        # Simple LRU-like eviction for reference (just last inserted)
        k = list(self._data.keys())[-1]
        val = self._data.pop(k)
        size = self._sizes.pop(k)
        self._currsize -= size
        return k, val
    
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


@given(st.integers(min_value=0, max_value=10), st.integers(min_value=1, max_value=5))
def test_init_maxsize_and_currsize(maxsize, num_items):
    """Test that initialization sets maxsize and starts with currsize=0."""
    cache = Cache(maxsize=maxsize)
    assert cache.maxsize == maxsize
    assert cache.currsize == 0
    ref = RefCache(maxsize=maxsize)
    for i in range(num_items):
        cache[i] = i * 2
        ref[i] = i * 2
    assert cache.currsize == ref.currsize


@given(st.integers(min_value=0, max_value=20))
def test_setitem_single_item_with_custom_getsizeof(size_limit, custom_sizes):
    """Test setitem with custom getsizeof function."""
    cache = Cache(maxsize=size_limit, getsizeof=lambda x: custom_sizes[x])
    sizes = {i: custom_sizes[i] for i in range(21)}
    for i in range(21):
        cache[i] = i
    assert cache.currsize == sum(sizes.values())
    ref = RefCache(maxsize=size_limit, getsizeof=lambda x: custom_sizes[x])
    for i in range(21):
        ref[i] = i
    assert cache.currsize == ref.currsize


def test_setitem_value_too_large():
    """Test that setting a value larger than maxsize raises ValueError."""
    cache = Cache(maxsize=5)
    try:
        cache["key"] = "x" * 10  # Default getsizeof returns 1, so this should pass
    except ValueError:
        pytest.fail("Should not raise for default getsizeof")
    
    # Test with custom getsizeof where value exceeds maxsize
    cache2 = Cache(maxsize=3, getsizeof=lambda x: len(x))
    try:
        cache2["key"] = "x" * 5
        pytest.fail("Should raise ValueError for value too large")
    except ValueError:
        pass  # Expected


def test_setitem_update_existing_key():
    """Test updating an existing key reduces size correctly."""
    cache = Cache(maxsize=100, getsizeof=lambda x: 10)
    cache["a"] = 1
    assert cache.currsize == 10
    cache["a"] = 2  # Same size
    assert cache.currsize == 10
    cache["a"] = 3  # Still same size
    assert cache.currsize == 10


def test_setitem_increase_size_evicts():
    """Test that increasing item size triggers eviction when at capacity."""
    cache = Cache(maxsize=10, getsizeof=lambda x: 1)
    for i in range(10):
        cache[i] = i
    assert cache.currsize == 10
    
    # Now increase size of one item to trigger eviction
    cache[0] = "x" * 2  # Size becomes 2
    assert cache.currsize == 11  # Should have evicted something


def test_delitem_updates_currsize():
    """Test that deleting an item correctly updates currsize."""
    cache = Cache(maxsize=100, getsizeof=lambda x: 5)
    cache["a"] = 1
    cache["b"] = 2
    cache["c"] = 3
    assert cache.currsize == 15
    del cache["b"]
    assert cache.currsize == 10


def test_contains_with_missing_key():
    """Test __contains__ returns False for missing keys."""
    cache = Cache(maxsize=10)
    assert "existing" not in cache
    cache["existing"] = 1
    assert "existing" in cache


def test_pop_with_default_and_marker():
    """Test pop behavior with default values and marker."""
    cache = Cache(maxsize=10)
    
    # Pop existing key
    result = cache.pop("nonexistent", "default")
    assert result == "default"
    
    # Pop nonexistent without default should raise
    try:
        cache.pop("still_missing")
        pytest.fail("Should raise KeyError")
    except KeyError:
        pass


def test_setdefault_with_existing_key():
    """Test setdefault returns existing value without inserting."""
    cache = Cache(maxsize=10)
    cache["a"] = 1
    result = cache.setdefault("a", 999)
    assert result == 1
    assert cache["a"] == 1  # Value unchanged


def test_setdefault_with_new_key():
    """Test setdefault inserts new key with default value."""
    cache = Cache(maxsize=10)
    result = cache.setdefault("new", 42)
    assert result == 42
    assert cache["new"] == 42


def test_iter_and_len():
    """Test iteration and length work correctly."""
    cache = Cache(maxsize=10)
    items = [1, 2, 3, 4, 5]
    for i, val in enumerate(items):
        cache[i] = val
    
    assert len(cache) == 5
    expected_keys = [0, 1, 2, 3, 4]
    actual_keys = sorted(list(cache))
    assert actual_keys == expected_keys


def test_repr_shows_data_and_sizes():
    """Test repr shows correct data representation."""
    cache = Cache(maxsize=100)
    cache["a"] = 1
    cache["b"] = 2
    repr_str = repr(cache)
    assert "Cache" in repr_str
    assert "maxsize=" in repr_str
    assert "currsize=" in repr_str
    assert "a" in repr_str
    assert "b" in repr_str


def test_boundary_equal_size_no_eviction():
    """Test that adding item equal to remaining space does not evict."""
    cache = Cache(maxsize=10, getsizeof=lambda x: 1)
    for i in range(9):
        cache[i] = i
    assert cache.currsize == 9
    
    # Add one more item of size 1 - should fit exactly
    cache[9] = 9
    assert cache.currsize == 10
    assert len(cache) == 10
    
    # Try to add another item of size 1 - should evict
    cache[10] = 10
    assert cache.currsize == 10
    assert len(cache) == 10


@given(st.lists(st.integers(min_value=0, max_value=5), min_size=0, max_size=10))
def test_random_operations_consistency(seq):
    """Random sequence of operations should be consistent with reference."""
    cache = Cache(maxsize=5, getsizeof=lambda x: 1)
    ref = RefCache(maxsize=5, getsizeof=lambda x: 1)
    
    for op in seq:
        if op == "set":
            key, val = op.split(":")
            cache[int(key)] = int(val)
            ref[int(key)] = int(val)
        elif op.startswith("get:"):
            key = int(op.split(":")[1])
            c_val = cache.get(key, "__MISS__")
            r_val = ref.get(key, "__MISS__")
            assert c_val == r_val, f"Mismatch on get({key}): cache={c_val}, ref={r_val}"
        elif op.startswith("del:"):
            key = int(op.split(":")[1])
            if key in cache:
                del cache[key]
                del ref[key]
        elif op == "clear":
            cache.clear()
            ref.clear()
        elif op.startswith("pop:"):
            key = int(op.split(":")[1])
            d = cache.pop(key, "__DEFAULT__")
            r = ref.pop(key, "__DEFAULT__")
            assert d == r, f"Mismatch on pop({key}): cache={d}, ref={r}"
    
    assert cache.currsize == ref.currsize, f"Size mismatch: {cache.currsize} vs {ref.currsize}"


def test_missing_method_raises_keyerror():
    """Test that __missing__ raises KeyError by default."""
    cache = Cache(maxsize=10)
    try:
        _ = cache["nonexistent"]
        pytest.fail("Should raise KeyError from __missing__")
    except KeyError as e:
        assert str(e) == "nonexistent"


def test_get_with_default_returns_default_on_missing():
    """Test get method returns default for missing keys."""
    cache = Cache(maxsize=10)
    result = cache.get("missing", "my_default")
    assert result == "my_default"
    
    cache["present"] = 1
    result = cache.get("present", "should_not_be_used")
    assert result == 1
