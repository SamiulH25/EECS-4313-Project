from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import Cache


class RefCache:
    """Reference implementation for testing Cache behavior."""
    def __init__(self, maxsize, getsizeof=None):
        self._data = {}
        self._sizes = {}
        self._currsize = 0
        self._maxsize = maxsize
        self._getsizeof = getsizeof if getsizeof is not None else (lambda v: 1)

    def popitem(self):
        if self._data:
            key = next(iter(self._data))
            size = self._sizes.pop(key)
            del self._data[key]
            self._currsize -= size
            return key, None

    def __setitem__(self, key, value):
        maxsize = self._maxsize
        size = self._getsizeof(value)
        if size > maxsize:
            raise ValueError("value too large")
        old_size = self._sizes.get(key, 0)
        if key not in self._data or old_size < size:
            while self._currsize + size > maxsize:
                self.popitem()
        self._data[key] = value
        self._sizes[key] = size
        self._currsize += size - old_size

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

    def get(self, key, default=None):
        if key in self:
            return self._data[key]
        return default

    def pop(self, key, default=__marker):
        if key in self:
            value = self._data.pop(key)
            size = self._sizes.pop(key)
            self._currsize -= size
            return value
        elif default is __marker:
            raise KeyError(key)
        return default

    @staticmethod
    def __marker():
        return object()

    @property
    def currsize(self):
        return self._currsize

    @property
    def maxsize(self):
        return self._maxsize


__marker = object()


@pytest.mark.parametrize("maxsize", [0, 1, 5, 10])
def test_init_with_custom_getsizeof(maxsize):
    """Test that custom getsizeof is stored and used correctly on initialization."""
    sizes_seen = []
    def custom_getsizeof(v):
        sizes_seen.append(v)
        return v * 2

    c = Cache(maxsize=maxsize, getsizeof=custom_getsizeof)
    assert c.getsizeof == custom_getsizeof
    assert c.currsize == 0
    assert c.maxsize == maxsize


@given(st.integers(min_value=-10, max_value=10), st.integers(min_value=1, max_value=100))
def test_setitem_multiple_sizes_consistency(k, val_size):
    """Test that currsize updates correctly when setting items of various sizes."""
    c = Cache(maxsize=1000, getsizeof=lambda v: val_size)
    expected_currsize = 0
    
    for i in range(10):
        c[k] = f"v{i}"
        expected_currsize += val_size
        assert c.currsize == expected_currsize, f"After {i+1} insertions, currsize should be {expected_currsize}, got {c.currsize}"
    
    # Delete some
    for i in range(5):
        del c[k]
        expected_currsize -= val_size
        assert c.currsize == expected_currsize, f"After {5-i} deletions, currsize should be {expected_currsize}, got {c.currsize}"


@given(st.integers(min_value=1, max_value=10), st.integers(min_value=1, max_value=50))
def test_setitem_boundary_equal_size_no_eviction(num_items, item_size):
    """Test boundary case where total size equals maxsize exactly."""
    c = Cache(maxsize=num_items * item_size, getsizeof=lambda v: item_size)
    
    for i in range(num_items):
        c[i] = f"v{i}"
    
    assert len(c) == num_items
    assert c.currsize == num_items * item_size
    assert c.maxsize == num_items * item_size
    
    # Adding one more should trigger eviction
    c[num_items] = f"v{num_items}"
    assert len(c) == num_items
    assert c.currsize == num_items * item_size


@given(st.integers(min_value=1, max_value=10), st.integers(min_value=1, max_value=20))
def test_setitem_exceeding_maxsize_triggers_eviction(num_items, item_size):
    """Test that exceeding maxsize triggers appropriate eviction."""
    c = Cache(maxsize=(num_items - 1) * item_size, getsizeof=lambda v: item_size)
    
    for i in range(num_items):
        c[i] = f"v{i}"
    
    assert len(c) <= num_items
    assert c.currsize <= c.maxsize


@given(st.lists(st.integers(min_value=0, max_value=50), min_size=1, max_size=10))
def test_setitem_preserves_existing_key_with_same_size(keys):
    """Test that updating existing key with same size doesn't change currsize incorrectly."""
    c = Cache(maxsize=1000, getsizeof=lambda v: 1)
    
    initial_len = len(c) if hasattr(c, '__len__') else 0
    
    for k in keys:
        c[k] = "same"
    
    # Each unique key should be present once
    assert len(c) == len(set(keys))


@given(st.integers(min_value=1, max_value=20), st.integers(min_value=1, max_value=50))
def test_popitem_removes_correctly_and_updates_sizes(num_items, item_size):
    """Test that popitem removes an item and updates currsize."""
    c = Cache(maxsize=1000, getsizeof=lambda v: item_size)
    
    for i in range(num_items):
        c[i] = f"v{i}"
    
    initial_currsize = c.currsize
    initial_len = len(c)
    
    for _ in range(min(3, initial_len)):
        key, value = c.popitem()
        assert key in c.__dict__.get('__data', {}) or key not in c
        assert c.currsize == initial_currsize - item_size
        assert len(c) == initial_len - 1


@given(st.lists(st.text(), min_size=1, max_size=5))
def test_iter_order_is_insertion_order(items):
    """Test that iteration order matches insertion order."""
    c = Cache(maxsize=1000)
    
    for item in items:
        c[item] = item
    
    expected = list(items)
    actual = list(c)
    
    assert actual == expected


@given(st.integers(min_value=1, max_value=20))
def test_contains_consistent_with_iteration(n):
    """Test that __contains__ is consistent with iteration and __len__."""
    c = Cache(maxsize=1000)
    
    for i in range(n):
        c[i] = i
    
    for i in range(n):
        assert i in c
        assert i in list(c)
    
    for j in range(n, n + 5):
        assert j not in c
        assert j not in list(c)


@given(st.integers(min_value=1, max_value=10), st.integers(min_value=1, max_value=50))
def test_setitem_update_existing_key_correctly_updates_size(num_keys, item_size):
    """Test that updating existing key with different size updates currsize correctly."""
    c = Cache(maxsize=1000, getsizeof=lambda v: item_size)
    
    # Insert with small size
    c[0] = "small"
    
    # Update with larger size
    c[0] = "larger"
    
    assert c.currsize == item_size * 2  # Was 1, now 2
    
    # Update with smaller size
    c[0] = "tiny"
    
    assert c.currsize == item_size  # Should go back to 1