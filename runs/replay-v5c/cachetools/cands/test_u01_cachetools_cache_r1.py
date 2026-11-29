from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import Cache


class ReferenceCache:
    """Reference implementation for testing Cache correctness."""
    def __init__(self, maxsize, getsizeof=None):
        self.maxsize = maxsize
        self._data = {}
        self._sizes = {}
        self._currsize = 0
        if getsizeof is None:
            self.getsizeof = lambda v: 1
        else:
            self.getsizeof = getsizeof

    def __setitem__(self, key, value):
        size = self.getsizeof(value)
        if key not in self._data or self._sizes[key] < size:
            while self._currsize + size > self.maxsize:
                k, v = self._popitem()
            # For reference, we just evict oldest (FIFO-like)
            if self._data:
                oldest_key = next(iter(self._data))
                del self._data[oldest_key]
                del self._sizes[oldest_key]
                self._currsize -= self._sizes[oldest_key]
        self._data[key] = value
        self._sizes[key] = size
        if key not in self._sizes:
            diff = size
        else:
            diff = size - self._sizes[key]
        self._sizes[key] = size
        self._currsize += diff

    def _popitem(self):
        """Pop and return an arbitrary item."""
        if not self._data:
            raise KeyError("pop from empty cache")
        key = next(iter(self._data))
        size = self._sizes.pop(key)
        del self._data[key]
        self._currsize -= size
        return key, self._data.get(key)

    def __getitem__(self, key):
        if key not in self._data:
            raise KeyError(key)
        return self._data[key]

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

    def clear(self):
        self._data.clear()
        self._sizes.clear()
        self._currsize = 0

    @property
    def currsize(self):
        return self._currsize

    @property
    def maxsize(self):
        return self._maxsize


# Test 1: Default getsizeof behavior and initialization
def test_default_getsizeof():
    c = Cache(maxsize=10)
    assert c.currsize == 0
    assert c.getsizeof(42) == 1
    assert c.getsizeof(None) == 1
    assert c.getsizeof([]) == 1


# Test 2: Custom getsizeof function
def test_custom_getsizeof():
    def my_size(v):
        if isinstance(v, int):
            return 3
        return 1
    
    c = Cache(maxsize=10, getsizeof=my_size)
    c[1] = 42
    assert c.currsize == 3
    assert c.getsizeof(42) == 3


# Test 3: __init__ with getsizeof=None uses default
def test_init_with_none_getsizeof():
    c = Cache(maxsize=5, getsizeof=None)
    assert c.getsizeof is Cache.getsizeof
    c[1] = "a"
    assert c.currsize == 1


# Test 4: __init__ with custom getsizeof uses it
def test_init_with_custom_getsizeof():
    c = Cache(maxsize=5, getsizeof=lambda v: 2)
    assert c.getsizeof is not Cache.getsizeof
    c[1] = "a"
    assert c.currsize == 2


# Test 5: Boundary check for value too large (< vs <=)
def test_value_too_large_boundary():
    c = Cache(maxsize=5, getsizeof=lambda v: v)
    c[1] = 3  # size 3, fits
    assert c.currsize == 3
    try:
        c[2] = 6  # size 6, should fail
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    assert c.currsize == 3


# Test 6: Value exactly at maxsize boundary
def test_value_at_maxsize_boundary():
    c = Cache(maxsize=5, getsizeof=lambda v: v)
    c[1] = 3  # size 3, fits
    c[2] = 2  # total 5, exactly at maxsize
    assert c.currsize == 5
    c[3] = 1  # size 1, fits (total 6 would exceed)
    assert c.currsize == 6


# Test 7: Eviction when adding exceeds maxsize
def test_eviction_on_add():
    c = Cache(maxsize=5, getsizeof=lambda v: 2)
    c[1] = "a"  # size 2
    c[2] = "b"  # size 2, total 4
    c[3] = "c"  # size 2, total 6 -> eviction needed
    assert len(c) == 2  # Should have evicted one item
    assert c.currsize <= 5


# Test 8: setdefault with existing key
def test_setdefault_existing_key():
    c = Cache(maxsize=10)
    c[1] = "original"
    result = c.setdefault(1, "new")
    assert result == "original"
    assert c[1] == "original"


# Test 9: setdefault with new key
def test_setdefault_new_key():
    c = Cache(maxsize=10)
    result = c.setdefault(1, "new")
    assert result == "new"
    assert c[1] == "new"


# Test 10: pop with default marker
def test_pop_with_default_marker():
    c = Cache(maxsize=10)
    c[1] = "value"
    result = c.pop(1)
    assert result == "value"
    assert 1 not in c
    assert len(c) == 0


# Test 11: pop with explicit default
def test_pop_with_explicit_default():
    c = Cache(maxsize=10)
    result = c.pop(1, "default_val")
    assert result == "default_val"
    assert len(c) == 0


# Test 12: pop raises KeyError when key missing and no default
def test_pop_raises_keyerror_when_missing():
    c = Cache(maxsize=10)
    with pytest.raises(KeyError):
        c.pop(1)


# Test 13: Cross-method consistency: contains vs getitem at boundary
@given(st.integers(min_value=-100, max_value=100), st.integers(min_value=1, max_value=50))
def test_contains_agrees_with_getitem_at_boundary(size, maxsize):
    ref = ReferenceCache(maxsize=maxsize, getsizeof=lambda v: 1)
    c = Cache(maxsize=maxsize, getsizeof=lambda v: 1)
    
    # Clear both
    ref.clear()
    c.clear()
    
    # Insert items up to capacity
    for i in range(size):
        ref[i] = i
        c[i] = i
    
    # Check that contains and getitem agree for all keys
    for key in range(-10, size + 10):
        in_ref = key in ref
        in_c = key in c
        
        if in_ref:
            try:
                ref[key]
                reachable_ref = True
            except KeyError:
                reachable_ref = False
        else:
            reachable_ref = False
            
        if in_c:
            try:
                c[key]
                reachable_c = True
            except KeyError:
                reachable_c = False
        else:
            reachable_c = False
        
        assert in_ref == in_c, f"Contains mismatch for key {key}"
        assert reachable_ref == reachable_c, f"Getitem reachability mismatch for key {key}"
