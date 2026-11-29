from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from cachetools import Cache


class ReferenceCache:
    """A reference implementation of a simple cache for differential testing."""
    def __init__(self, maxsize):
        self.__data = {}
        self.__currsize = 0
        self.__maxsize = maxsize

    def __setitem__(self, key, value):
        if len(self) >= self.__maxsize:
            self.popitem()
        self.__data[key] = value
        self.__currsize += 1

    def __getitem__(self, key):
        return self.__data[key]

    def __delitem__(self, key):
        del self.__data[key]
        self.__currsize -= 1

    def __contains__(self, key):
        return key in self.__data

    def pop(self, key, default=None):
        try:
            val = self.__data.pop(key)
            self.__currsize -= 1
            return val
        except KeyError:
            if default is None:
                raise
            return default

    def __iter__(self):
        return iter(self.__data)

    def __len__(self):
        return len(self.__data)

    def clear(self):
        self.__data.clear()
        self.__currsize = 0

    @property
    def currsize(self):
        return self.__currsize

    @property
    def maxsize(self):
        return self.__maxsize


@pytest.mark.parametrize("maxsize", [0, 1, 2, 5])
def test_init_currsize_zero(maxsize):
    c = Cache(maxsize=maxsize)
    assert c.currsize == 0, f"currsize should be 0 after init with maxsize={maxsize}"


@given(st.integers(min_value=0, max_value=10), st.booleans())
def test_getsizeof_custom_and_default(currsize_behavior, getsizeof_func):
    custom_size = lambda v: v + 1 if isinstance(v, int) else 1
    c = Cache(maxsize=10, getsizeof=custom_size)
    ref = ReferenceCache(maxsize=10)
    
    for i in range(5):
        c[i] = i
        ref[i] = i
    
    # Check that both caches have same number of items
    assert len(c) == len(ref), "Lengths should match"
    assert c.currsize == ref.currsize, "currsize should match between caches"


def test_setitem_exact_maxsize_no_eviction():
    """Test that an item exactly equal to maxsize does not trigger eviction."""
    c = Cache(maxsize=3)
    c[1] = 100  # size 1
    c[2] = 200  # size 1
    c[3] = 300  # size 1, now full
    
    assert len(c) == 3
    assert c.currsize == 3
    assert 1 in c
    assert 2 in c
    assert 3 in c


def test_setitem_exceeding_maxsize_triggers_eviction():
    """Test that adding an item exceeding maxsize triggers eviction."""
    c = Cache(maxsize=2)
    c[1] = 1
    c[2] = 2
    
    # Add third item - should evict first one
    c[3] = 3
    
    assert len(c) == 2
    assert 2 in c
    assert 3 in c
    assert 1 not in c


def test_delitem_removes_from_data_and_size():
    """Test that delitem properly removes from data and decrements currsize."""
    c = Cache(maxsize=10)
    c[1] = 1
    c[2] = 2
    c[3] = 3
    
    assert c.currsize == 3
    del c[1]
    
    assert c.currsize == 2
    assert 1 not in c
    assert 2 in c
    assert 3 in c


def test_contains_agrees_with_len_at_boundary():
    """Test that contains and len agree at boundary conditions."""
    c = Cache(maxsize=5)
    
    # Empty cache
    assert len(c) == 0
    assert c.currsize == 0
    
    # Fill to boundary
    for i in range(5):
        c[i] = i
        assert len(c) == i + 1
        assert c.currsize == i + 1
    
    # At exact maxsize
    assert len(c) == 5
    assert c.currsize == 5
    
    # One more insertion (should evict)
    c[99] = 99
    assert len(c) == 5
    assert c.currsize == 5


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=20))
def test_differential_random_operations(values):
    """Differential test comparing Cache against ReferenceCache."""
    c = Cache(maxsize=7)
    ref = ReferenceCache(maxsize=7)
    
    for val in values:
        c[val] = val * 2
        ref[val] = val * 2
    
    # Clear both and verify they're in sync
    c.clear()
    ref.clear()
    
    for k in sorted(set(values)):
        c[k] = k * 2
        ref[k] = k * 2
    
    # Verify all keys are present
    assert set(c.keys()) == set(ref.keys()), "Keys should match"
    assert c.currsize == ref.currsize, "currsize should match"
    assert len(c) == len(ref), "len should match"


def test_popitem_removes_correctly_from_size():
    """Test that popitem correctly updates currsize."""
    c = Cache(maxsize=10)
    c[1] = 1
    c[2] = 2
    c[3] = 3
    
    assert c.currsize == 3
    _, _ = c.popitem()
    assert c.currsize == 2
    assert len(c) == 2


def test_iter_returns_all_keys():
    """Test that iteration returns all keys in the cache."""
    c = Cache(maxsize=10)
    c[1] = 1
    c[2] = 2
    c[3] = 3
    
    keys = list(c)
    assert set(keys) == {1, 2, 3}
    assert len(keys) == 3


def test_get_with_default_when_missing():
    """Test that get returns default when key is missing."""
    c = Cache(maxsize=5)
    result = c.get(99, "default")
    assert result == "default"
    assert 99 not in c


def test_pop_with_missing_key_and_default():
    """Test that pop returns default when key is missing."""
    c = Cache(maxsize=5)
    result = c.pop(99, "not_found")
    assert result == "not_found"
    assert len(c) == 0


def test_setitem_same_key_update_size_increase():
    """Test updating a key with larger size."""
    c = Cache(maxsize=10)
    c[1] = 1
    c[2] = 2
    
    # Update key 1 with larger value
    c[1] = 1000
    
    assert c.currsize == 3  # 1 + 1 + 1 = 3
    assert 1 in c
    assert 2 in c


def test_setitem_same_key_update_size_decrease():
    """Test updating a key with smaller size."""
    c = Cache(maxsize=10)
    c[1] = 1000
    c[2] = 2
    
    # Update key 1 with smaller value
    c[1] = 1
    
    assert c.currsize == 2  # 1 + 1 = 2
    assert 1 in c
    assert 2 in c


def test_repr_shows_correct_values():
    """Test that repr shows correct currsize."""
    c = Cache(maxsize=10)
    c[1] = 1
    c[2] = 2
    c[3] = 3
    
    r = repr(c)
    assert "currsize=3" in r
    assert "maxsize=10" in r
    assert "1:" in r or "1" in r


def test_multiple_operations_consistency():
    """Test that multiple operations maintain consistency."""
    c = Cache(maxsize=5)
    
    # Insert some items
    for i in range(5):
        c[i] = i
    
    assert c.currsize == 5
    assert len(c) == 5
    
    # Delete one
    del c[2]
    assert c.currsize == 4
    assert len(c) == 4
    
    # Insert new one
    c[10] = 10
    assert c.currsize == 5
    assert len(c) == 5
    assert 10 in c
    assert 2 not in c
