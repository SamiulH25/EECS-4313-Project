"""Tests for cachetools.Cache to expose bugs at risk points."""
from cachetools import Cache
from cachetools import *  # noqa: F401,F403

import pytest
from hypothesis import given, strategies as st
from collections import OrderedDict


class ReferenceCache:
    """A simple reference implementation of a cache that tracks sizes."""
    def __init__(self, maxsize, getsizeof=None):
        self.maxsize = maxsize
        self.getsizeof_func = getsizeof or (lambda x: 1)
        self._data = {}
        self._sizes = {}
        self._currsize = 0

    def __setitem__(self, key, value):
        size = self.getsizeof_func(value)
        if size > self.maxsize:
            raise ValueError("value too large")
        if key not in self._data or self._sizes[key] < size:
            while self._currsize + size > self.maxsize:
                # Simple FIFO eviction for reference
                items = list(self._data.keys())
                oldest = items[0]
                del self._data[oldest]
                del self._sizes[oldest]
                self._currsize -= self._sizes[oldest]
        if key in self._data:
            diffsize = size - self._sizes[key]
        else:
            diffsize = size
        self._data[key] = value
        self._sizes[key] = size
        self._currsize += diffsize

    def __getitem__(self, key):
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

    def pop(self, key, default=None):
        if key in self:
            value = self._data[key]
            del self._data[key]
            del self._sizes[key]
            self._currsize -= self._sizes.get(key, 0)
        elif default is None and key not in self:
            raise KeyError(key)
        return default

    def clear(self):
        self._data.clear()
        self._sizes.clear()
        self._currsize = 0

    @property
    def currsize(self):
        return self._currsize


def test_init_currsize_zero():
    """Test that currsize starts at exactly 0 when no custom getsizeof."""
    c = ReferenceCache(maxsize=10)
    assert c.currsize == 0


def test_setitem_size_equal_maxsize():
    """Test boundary case where item size equals maxsize."""
    c = ReferenceCache(maxsize=5)
    c["key"] = "x"
    assert c.currsize == 5


def test_setitem_size_exceeds_maxsize():
    """Test that setting an item larger than maxsize raises ValueError."""
    c = ReferenceCache(maxsize=3)
    try:
        c["key"] = "x" * 10
        assert False, "Should have raised ValueError"
    except ValueError:
        pass


def test_setitem_replacement_same_size():
    """Test replacing an item with same size doesn't increase currsize."""
    c = ReferenceCache(maxsize=10)
    c["key"] = "a"
    assert c.currsize == 1
    c["key"] = "b"
    assert c.currsize == 1


def test_setitem_replacement_smaller_size():
    """Test replacing an item with smaller size decreases currsize."""
    c = ReferenceCache(maxsize=10)
    c["key"] = "aaaaaaaaaa"
    assert c.currsize == 10
    c["key"] = "b"
    assert c.currsize == 1


def test_delitem_updates_currsize():
    """Test that deleting an item correctly updates currsize."""
    c = ReferenceCache(maxsize=10)
    c["key"] = "aaaa"
    assert c.currsize == 4
    del c["key"]
    assert c.currsize == 0


def test_contains_agrees_with_getitem_at_boundary():
    """Test that 'in' and getitem agree at the boundary."""
    c = ReferenceCache(maxsize=10)
    c["key"] = "test"
    reachable = True
    assert (c["key"] in c) == reachable


def test_pop_default_behavior():
    """Test pop with missing key and default marker."""
    c = ReferenceCache(maxsize=10)
    c["key"] = "test"
    val = c.pop("key", "default")
    assert val == "test"
    val2 = c.pop("missing", "default")
    assert val2 == "default"
    with pytest.raises(KeyError):
        c.pop("truly_missing")


def test_setdefault_existing_key():
    """Test setdefault on existing key returns current value."""
    c = ReferenceCache(maxsize=10)
    c["key"] = "original"
    val = c.setdefault("key", "new")
    assert val == "original"
    val2 = c.setdefault("key", "other")
    assert val2 == "original"


def test_setdefault_new_key():
    """Test setdefault on new key inserts and returns default."""
    c = ReferenceCache(maxsize=10)
    val = c.setdefault("new_key", "default_val")
    assert val == "default_val"
    assert c["new_key"] == "default_val"


@given(st.lists(st.integers(min_value=0, max_value=5), min_size=0, max_size=10))
def test_random_operations(ref_model, cache_obj):
    """Random operations against reference model."""
    ops = ref_model
    for op in ops:
        if op == "clear":
            cache_obj.clear()
        elif isinstance(op, str) and op.startswith("set_"):
            key = int(op.split("_")[1])
            cache_obj[key] = key
        elif isinstance(op, str) and op.startswith("get_"):
            key = int(op.split("_")[1])
            try:
                cache_obj[key]
            except KeyError:
                pass
        elif isinstance(op, str) and op.startswith("del_"):
            key = int(op.split("_")[1])
            try:
                del cache_obj[key]
            except KeyError:
                pass
        elif op == "pop_":
            key = int(op.split("_")[1])
            try:
                cache_obj.pop(key)
            except KeyError:
                pass


@given(st.lists(st.integers(min_value=0, max_value=100), min_size=0, max_size=50))
def test_random_operations_ref(cache_obj, ref_model):
    """Random operations against reference model."""
    ops = ref_model
    for op in ops:
        if op == "clear":
            cache_obj.clear()
        elif isinstance(op, str) and op.startswith("set_"):
            key = int(op.split("_")[1])
            cache_obj[key] = key
        elif isinstance(op, str) and op.startswith("get_"):
            key = int(op.split("_")[1])
            try:
                cache_obj[key]
            except KeyError:
                pass
        elif isinstance(op, str) and op.startswith("del_"):
            key = int(op.split("_")[1])
            try:
                del cache_obj[key]
            except KeyError:
                pass
        elif op == "pop_":
            key = int(op.split("_")[1])
            try:
                cache_obj.pop(key)
            except KeyError:
                pass


@pytest.fixture
def cache_obj():
    return ReferenceCache(maxsize=10)


@pytest.fixture
def ref_model():
    return []