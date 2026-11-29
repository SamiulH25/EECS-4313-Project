"""Tests for cachetools._TimedCache with focus on boundary and consistency checks."""
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict
from cachetools import _TimedCache


class FakeTimer:
    """A fake timer that returns a fixed value."""
    def __init__(self, value):
        self.value = value
    
    def __enter__(self):
        return self.value
    
    def __exit__(self, *args):
        pass


def create_cache(maxsize, timer=None):
    """Helper to create a cache with a specific maxsize and optional timer."""
    if timer is None:
        timer = FakeTimer(0)
    return _TimedCache(maxsize=maxsize, timer=timer)


# Test 1: Test __len__ at empty state
def test_len_empty():
    """Test that len() returns 0 for an empty cache."""
    c = create_cache(5)
    assert len(c) == 0


# Test 2: Test __len__ after adding items
def test_len_after_add():
    """Test that len() returns correct count after adding items."""
    c = create_cache(5)
    c[1] = "a"
    c[2] = "b"
    c[3] = "c"
    assert len(c) == 3


# Test 3: Test __len__ at maxsize boundary
def test_len_at_maxsize():
    """Test that len() returns maxsize when cache is full."""
    c = create_cache(5)
    for i in range(5):
        c[i] = f"value_{i}"
    assert len(c) == 5


# Test 4: Test __len__ exceeds maxsize (should still return actual count)
def test_len_exceeds_maxsize():
    """Test that len() returns actual count even when exceeding maxsize."""
    c = create_cache(3)
    c[1] = "a"
    c[2] = "b"
    c[3] = "c"
    # Cache might evict items but len should reflect current state
    assert len(c) <= 3


# Test 5: Test currsize equals len for non-expiring cache
def test_currsize_equals_len():
    """Test that currsize matches len when nothing expires."""
    c = create_cache(5)
    c[1] = "a"
    c[2] = "b"
    assert c.currsize == len(c)


# Test 6: Test __repr__ includes timer context
def test_repr_with_timer():
    """Test that __repr__ uses the timer context correctly."""
    c = create_cache(5)
    repr_str = repr(c)
    assert isinstance(repr_str, str)
    assert "maxsize" in repr_str.lower() or "5" in repr_str


# Test 7: Test clear removes all items
def test_clear_removes_all():
    """Test that clear() removes all items from cache."""
    c = create_cache(5)
    c[1] = "a"
    c[2] = "b"
    c.clear()
    assert len(c) == 0
    assert 1 not in c
    assert 2 not in c


# Test 8: Test get with default value
def test_get_with_default():
    """Test that get() returns default for missing keys."""
    c = create_cache(5)
    result = c.get(999, "default")
    assert result == "default"


# Test 9: Test pop with default value
def test_pop_with_default():
    """Test that pop() returns default for missing keys."""
    c = create_cache(5)
    result = c.pop(999, "default")
    assert result == "default"


# Test 10: Test setdefault returns existing value
def test_setdefault_existing():
    """Test that setdefault() returns existing value for present keys."""
    c = create_cache(5)
    c[1] = "original"
    result = c.setdefault(1, "new")
    assert result == "original"
    assert c[1] == "original"


# Test 11: Test setdefault adds new value
def test_setdefault_new():
    """Test that setdefault() adds new value for missing keys."""
    c = create_cache(5)
    result = c.setdefault(1, "new")
    assert result == "new"
    assert c[1] == "new"


# Test 12: Differential test comparing _TimedCache against reference dict
@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_timedcache_vs_ref_dict(cache_keys):
    """Compare _TimedCache behavior against a simple reference dict."""
    ref = {}
    timed = create_cache(100)  # Large enough to avoid eviction
    
    for key in cache_keys:
        value = key * 2
        ref[key] = value
        timed[key] = value
    
    for key in cache_keys:
        assert timed[key] == ref[key], f"Value mismatch for key {key}"
        assert timed.get(key) == ref.get(key), f"Get mismatch for key {key}"
        assert key in timed == (key in ref), f"Contains mismatch for key {key}"
        assert len(timed) == len(ref), f"Len mismatch: {len(timed)} vs {len(ref)}"
        assert timed.currsize == len(ref), f"currsize mismatch: {timed.currsize} vs {len(ref)}"


# Test 13: Cross-method consistency - contains vs getitem at boundary
def test_contains_agrees_with_getitem():
    """Test that 'in' operator agrees with __getitem__ at boundaries."""
    c = create_cache(5)
    
    # Add some items
    for i in range(3):
        c[i] = i
    
    # Check agreement for existing keys
    for i in range(3):
        try:
            c[i]
            reachable = True
        except KeyError:
            reachable = False
        assert (i in c) == reachable, f"Mismatch for key {i}: in={i in c}, getitem={reachable}"
    
    # Check agreement for non-existing key
    try:
        c[999]
        reachable = True
    except KeyError:
        reachable = False
    assert (999 in c) == reachable, f"Mismatch for key 999: in={999 in c}, getitem={reachable}"


# Test 14: Equivalent call forms for get and pop
def test_equivalent_call_forms():
    """Test that omitting arguments behaves same as passing defaults explicitly."""
    c = create_cache(5)
    c[1] = "a"
    
    # Test get with and without default
    result1 = c.get(1)
    result2 = c.get(1, None)
    assert result1 == result2 == "a"
    
    result3 = c.get(999)
    result4 = c.get(999, None)
    assert result3 == result4 == None
    
    # Test pop with and without default
    del c[1]
    result5 = c.pop(999)
    result6 = c.pop(999, None)
    assert result5 == result6 == None
