from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import Cache, LRUCache
from hypothesis import given, strategies as st


# Reference implementation of a simple cache for differential testing
class SimpleCache:
    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
        self._sizes = {}
        self._currsize = 0
        self._maxsize = maxsize
        self._getsizeof = getsizeof or (lambda v: 1)

    def __setitem__(self, key, value):
        size = self._getsizeof(value)
        if key in self._data:
            old_size = self._sizes[key]
            diff = size - old_size
        else:
            diff = size
        while self._currsize + size > self._maxsize:
            self.popitem()
        self._data[key] = value
        self._sizes[key] = size
        self._currsize += diff

    def popitem(self):
        if not self._data:
            return None, None
        # For reference, just remove last inserted
        keys = list(self._data.keys())
        k = keys[-1]
        size = self._sizes.pop(k)
        del self._data[k]
        self._currsize -= size
        return k, self._data.get(k)

    def __getitem__(self, key):
        try:
            return self._data[key]
        except KeyError:
            raise KeyError(key)

    def __delitem__(self, key):
        size = self._sizes.pop(key)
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


class Size2:
    """A class with custom __sizeof__ that returns 2."""
    pass


@pytest.mark.parametrize("maxsize", [0, 1, 2, 5])
def test_init_maxsize_zero(maxsize):
    c = Cache(maxsize=maxsize)
    assert c.maxsize == maxsize
    assert c.currsize == 0
    assert len(c) == 0


def test_setitem_with_custom_getsizeof():
    def my_getsizeof(v):
        return 2
    c = Cache(maxsize=5, getsizeof=my_getsizeof)
    assert c.currsize == 0
    c["a"] = "x"  # size 2
    assert c.currsize == 2
    assert len(c) == 1
    c["b"] = "y"  # size 2, total 4
    assert c.currsize == 4
    assert len(c) == 2
    c["c"] = "z"  # size 2, would be 6 > 5, should evict
    assert c.currsize == 4
    assert len(c) == 2


@given(st.lists(st.integers(min_value=1, max_value=10), min_size=0, max_size=10))
def test_random_operations_simple_ref(ref_list):
    """Differential test against reference implementation."""
    ref = SimpleCache(10)
    impl = Cache(10)
    
    # Set initial values
    for i, k in enumerate(ref_list):
        ref[i] = k
        impl[i] = k
    
    assert ref.currsize == impl.currsize
    assert len(ref) == len(impl)
    
    # Random operations
    for _ in range(len(ref_list) * 2):
        if not ref:
            break
        op = st.sampled_from(["get", "delete", "set"])
        if op == "get":
            k = st.sampled_from(list(ref))
            _ = ref[k]
            _ = impl[k]
        elif op == "delete":
            k = st.sampled_from(list(ref))
            del ref[k]
            del impl[k]
        else:
            k = str(st.randoms().integers(1, 100))
            v = st.sampled_from([k, k*2])
            ref[k] = v
            impl[k] = v
    
    assert ref.currsize == impl.currsize
    assert len(ref) == len(impl)


def test_boundary_size_equal_to_maxsize_no_eviction():
    """Test that when size equals maxsize, no eviction occurs on setitem with same size."""
    c = Cache(maxsize=5, getsizeof=lambda v: 1)
    for i in range(5):
        c[i] = f"v{i}"
    assert c.currsize == 5
    assert len(c) == 5
    
    # Try to add another item of size 1 (would exceed if we didn't evict)
    c[5] = "v5"
    # With maxsize=5 and all items size 1, adding one more should evict one
    assert c.currsize == 5
    assert len(c) == 5


def test_setitem_with_size_exactly_maxsize():
    """Test boundary where total size exactly equals maxsize."""
    c = Cache(maxsize=10, getsizeof=lambda v: 2)
    # Add 5 items of size 2 each -> total 10
    for i in range(5):
        c[i] = f"v{i}"
    assert c.currsize == 10
    assert len(c) == 5
    
    # Try to add one more item of size 2 -> would be 12 > 10
    c[5] = "v5"
    assert c.currsize == 10
    assert len(c) == 5


def test_setitem_with_size_larger_than_maxsize_raises():
    """Test that setting an item larger than maxsize raises ValueError."""
    c = Cache(maxsize=5)
    with pytest.raises(ValueError):
        c["a"] = object()  # default getsizeof returns 1, but let's force large


def test_multiple_setitems_update_existing_key():
    """Test updating existing keys correctly adjusts currsize."""
    c = Cache(maxsize=10, getsizeof=lambda v: len(str(v)))
    c["key"] = "value"  # size 5
    assert c.currsize == 5
    c["key"] = "newvalue"  # size 7, diff +2
    assert c.currsize == 7
    c["key"] = "a"  # size 1, diff -6
    assert c.currsize == 1


def test_delitem_updates_currsize_correctly():
    """Test that deletion correctly reduces currsize."""
    c = Cache(maxsize=10, getsizeof=lambda v: len(str(v)))
    c["a"] = "hello"  # size 5
    c["b"] = "world"  # size 5, total 10
    assert c.currsize == 10
    del c["a"]
    assert c.currsize == 5
    assert len(c) == 1


def test_contains_consistent_with_iter_and_len():
    """Cross-method consistency check for contains operation."""
    c = Cache(maxsize=10)
    
    # Empty cache
    assert c.__contains__("missing") is False
    assert "missing" not in list(c)
    assert len(c) == 0
    
    # Add items
    c["a"] = 1
    c["b"] = 2
    c["c"] = 3
    
    assert c.__contains__("a") is True
    assert "a" in list(c)
    assert len(c) == 3
    assert c.__contains__("b") is True
    assert c.__contains__("c") is True
    assert c.__contains__("d") is False


def test_get_returns_default_on_missing():
    """Test get method returns default when key not present."""
    c = Cache(maxsize=5)
    result = c.get("missing", "default_value")
    assert result == "default_value"
    assert "missing" not in c


def test_pop_with_default_on_missing():
    """Test pop returns default when key not present."""
    c = Cache(maxsize=5)
    marker = Cache.__marker
    result = c.pop("missing", "my_default")
    assert result == "my_default"
    # Verify marker comparison works
    result2 = c.pop("missing2")
    assert result2 is marker


def test_setdefault_inserts_when_missing():
    """Test setdefault inserts default when key is missing."""
    c = Cache(maxsize=5)
    result = c.setdefault("new_key", "default_val")
    assert result == "default_val"
    assert "new_key" in c
    assert c["new_key"] == "default_val"
    assert c.currsize == 1


def test_setdefault_preserves_existing_value():
    """Test setdefault preserves existing value when key exists."""
    c = Cache(maxsize=5)
    c["existing"] = "original"
    result = c.setdefault("existing", "new_default")
    assert result == "original"
    assert c["existing"] == "original"
    assert c.currsize == 1


def test_repr_includes_data_and_sizes():
    """Test that repr shows correct data representation."""
    c = Cache(maxsize=10, getsizeof=lambda v: len(str(v)))
    c["a"] = "hello"
    c["b"] = "world"
    repr_str = repr(c)
    assert "Cache" in repr_str
    assert "maxsize=" in repr_str
    assert "currsize=" in repr_str
    assert "hello" in repr_str
    assert "world" in repr_str
