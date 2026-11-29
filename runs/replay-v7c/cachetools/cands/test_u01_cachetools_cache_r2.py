from cachetools import *  # noqa: F401,F403
import pytest
from cachetools import Cache, LRUCache


def test_setitem_size_equal_maxsize_allows_insertion():
    """L74/L77: When size == maxsize, item should be allowed (not rejected)."""
    c = Cache(maxsize=5)
    c[1] = "a"
    assert len(c) == 1
    c[2] = "b"
    assert len(c) == 2
    c[3] = "c"
    assert len(c) == 3
    c[4] = "d"
    assert len(c) == 4
    # At boundary: adding one more of same size should trigger eviction and succeed
    c[5] = "e"
    assert len(c) == 5  # Should have evicted 1, kept 2-6


def test_setitem_size_exactly_maxsize_rejects():
    """L74: Value size > maxsize should raise ValueError."""
    c = Cache(maxsize=5)
    with pytest.raises(ValueError):
        c["x"] = "this_value_is_way_too_long_to_be_allowed"
    assert len(c) == 0


def test_pop_with_no_default_raises_key_error():
    """L114: When default is not provided (is marker), missing key raises KeyError."""
    c = Cache(maxsize=10)
    c[1] = "one"
    assert c.pop(1) == "one"
    with pytest.raises(KeyError):
        c.pop(999)  # Key doesn't exist and no default provided


def test_pop_with_default_returns_default_for_missing():
    """L114: When default is provided, missing key returns default without raising."""
    sentinel = object()
    c = Cache(maxsize=10)
    c[1] = "one"
    assert c.pop(1) == "one"
    result = c.pop(999, sentinel)
    assert result is sentinel


def test_setdefault_existing_key_returns_existing():
    """L121: When key exists, setdefault returns existing value without changing."""
    c = Cache(maxsize=10)
    c[1] = "original"
    result = c.setdefault(1, "new_value")
    assert result == "original"
    assert c[1] == "original"  # Unchanged


def test_setdefault_new_key_sets_and_returns_default():
    """L121: When key missing, setdefault sets it to default and returns it."""
    c = Cache(maxsize=10)
    result = c.setdefault(1, "new_value")
    assert result == "new_value"
    assert c[1] == "new_value"


def test_contains_agrees_with_getitem_at_boundary():
    """Cross-method consistency: k in c should agree with try/except c[k]."""
    c = Cache(maxsize=3)
    c[1] = "a"
    c[2] = "b"
    c[3] = "c"
    
    # Test presence
    assert (1 in c) == True
    assert (2 in c) == True
    assert (3 in c) == True
    
    # Test absence
    assert (4 in c) == False
    
    # After deletion
    del c[2]
    assert (2 in c) == False
    
    # Verify getitem also fails for absent
    try:
        c[2]
        reachable = True
    except KeyError:
        reachable = False
    assert (2 in c) == reachable


def test_iter_len_consistency_after_operations():
    """len(c) should always equal len(list(c))."""
    c = Cache(maxsize=10)
    c[1] = "a"
    assert len(c) == len(list(c))
    del c[1]
    assert len(c) == len(list(c))
    c[2] = "b"
    assert len(c) == len(list(c))
    c[3] = "c"
    assert len(c) == len(list(c))


def test_getitem_calls_missing_on_absent_key():
    """__getitem__ should call __missing__ when key not found."""
    class MyCache(Cache):
        def __missing__(self, key):
            raise KeyError(f"Missing: {key}")
    
    c = MyCache(maxsize=10)
    with pytest.raises(KeyError) as exc_info:
        c[999]
    assert str(exc_info.value) == "Missing: 999"


def test_currsize_zero_after_init():
    """__init__ should initialize currsize to exactly 0."""
    c = Cache(maxsize=10)
    assert c.currsize == 0


def test_delitem_updates_currsize_correctly():
    """Removing items should decrease currsize by their size."""
    c = Cache(maxsize=10)
    c[1] = "a"
    assert c.currsize == 1
    del c[1]
    assert c.currsize == 0
    c[2] = "b"
    c[3] = "c"
    assert c.currsize == 2
    del c[3]
    assert c.currsize == 1


def test_repr_shows_current_state():
    """__repr__ should show class name, data, maxsize, and currsize."""
    c = Cache(maxsize=5)
    c[1] = "a"
    c[2] = "b"
    repr_str = repr(c)
    assert "LRUCache" in repr_str or "Cache" in repr_str
    assert "{'1': 'a', '2': 'b'}" in repr_str or "'1': 'a'" in repr_str
    assert "maxsize=" in repr_str
    assert "currsize=" in repr_str


def test_custom_getsizeof_affects_size_tracking():
    """Custom getsizeof function should affect size calculations."""
    def custom_size(v):
        return len(str(v)) * 2
    
    c = Cache(maxsize=20, getsizeof=custom_size)
    c[1] = "ab"   # size = 4
    c[2] = "abc"  # size = 6
    assert c.currsize == 10
    c[3] = "abcd" # size = 8 -> would exceed, need eviction
    # Should evict smallest (size 4) then fit this
    assert c.currsize == 14  # 6 + 8
    assert 1 not in c  # Evicted
    assert 2 in c
    assert 3 in c