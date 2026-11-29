"""Tests for SortedKeyList._delete and irange with focus on risk points."""
from sortedcontainers import *
from sortedcontainers import SortedKeyList
from hypothesis import given, strategies as st
import pytest
import random

def prop_delete_maintains_len(r):
    """Deleting elements should maintain len = len(list)."""
    key = r.choice([lambda x: x, lambda x: -x, lambda x: x % 10])
    n = r.randint(0, 20)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    for _ in range(100):
        if len(skl) == 0:
            break
        i = r.randint(0, len(skl) - 1)
        val = list(skl)[i]
        skl.remove(val)
        assert len(skl) == len(list(skl))
        assert len(skl) == n - len(list(skl))

def prop_delete_updates_index(r):
    """After deletion, the internal index structure should remain consistent."""
    key = lambda x: x
    n = r.randint(1, 10)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    for _ in range(5):
        if len(skl) == 0:
            break
        i = r.randint(0, len(skl) - 1)
        val = list(skl)[i]
        skl.remove(val)
    result = list(skl)
    assert result == sorted(result)

def prop_irange_inclusive_default(r):
    """Default irange should be inclusive of both bounds."""
    key = lambda x: x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange())
    assert result == data
    result = list(skl.irange(inclusive=(True, True)))
    assert result == data

def prop_irange_exclusive_bounds(r):
    """irange with exclusive bounds should exclude those values."""
    key = lambda x: x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange(minimum=5, inclusive=(False, True)))
    expected = [x for x in data if x > 5]
    assert result == expected
    result = list(skl.irange(maximum=10, inclusive=(True, False)))
    expected = [x for x in data if x < 10]
    assert result == expected

def prop_irange_reverse_order(r):
    """irange with reverse=True should yield values in reverse order."""
    key = lambda x: x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange(reverse=True))
    assert result == list(reversed(data))
    result = list(skl.irange(minimum=5, maximum=10, reverse=True))
    expected = [x for x in data if 5 <= x <= 10][::-1]
    assert result == expected

def prop_irange_key_with_function(r):
    """irange_key should work with a key function."""
    key = lambda x: x % 5
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange_key(min_key=0, max_key=2))
    expected = [x for x in data if 0 <= x % 5 <= 2]
    assert result == expected

def prop_delete_boundary_load_factor(r):
    """Test deletion at the load factor boundary."""
    key = lambda x: x
    skl = SortedKeyList(range(100), key=key)
    skl._reset(10)
    for _ in range(50):
        if len(skl) == 0:
            break
        i = r.randint(0, len(skl) - 1)
        val = list(skl)[i]
        skl.remove(val)
    result = list(skl)
    assert result == sorted(result)

def prop_delete_single_element(r):
    """Deleting single element should work correctly."""
    key = lambda x: x
    skl = SortedKeyList([5], key=key)
    assert len(skl) == 1
    skl.remove(5)
    assert len(skl) == 0
    assert list(skl) == []

def prop_delete_first_element(r):
    """Deleting first element should work correctly."""
    key = lambda x: x
    n = r.randint(1, 10)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    assert len(skl) == n
    skl.remove(data[0])
    assert len(skl) == n - 1
    assert list(skl) == data[1:]

def prop_delete_last_element(r):
    """Deleting last element should work correctly."""
    key = lambda x: x
    n = r.randint(1, 10)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    assert len(skl) == n
    skl.remove(data[-1])
    assert len(skl) == n - 1
    assert list(skl) == data[:-1]

def prop_irange_none_bounds(r):
    """irange with None bounds should work."""
    key = lambda x: x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange())
    assert result == data
    result = list(skl.irange(minimum=None, maximum=5))
    assert result == list(range(5))
    result = list(skl.irange(minimum=3, maximum=None))
    assert result == list(range(3, 10))

def prop_irange_exact_bounds(r):
    """irange with exact bounds should include/exclude correctly."""
    key = lambda x: x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange(minimum=5, maximum=7, inclusive=(True, True)))
    assert result == [5, 6, 7]
    result = list(skl.irange(minimum=5, maximum=7, inclusive=(False, False)))
    assert result == [6]
    result = list(skl.irange(minimum=5, maximum=7, inclusive=(True, False)))
    assert result == [5, 6]
    result = list(skl.irange(minimum=5, maximum=7, inclusive=(False, True)))
    assert result == [6, 7]

def prop_irange_single_element(r):
    """irange with single element should work."""
    key = lambda x: x
    skl = SortedKeyList([5], key=key)
    result = list(skl.irange(minimum=5, maximum=5, inclusive=(True, True)))
    assert result == [5]
    result = list(skl.irange(minimum=5, maximum=5, inclusive=(False, False)))
    assert result == []

def prop_irange_empty_range(r):
    """irange with no matching elements should return empty."""
    key = lambda x: x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange(minimum=100, maximum=200))
    assert result == []
    result = list(skl.irange(minimum=100, maximum=200, inclusive=(True, True)))
    assert result == []

def prop_irange_with_key(r):
    """irange should work with key function."""
    key = lambda x: -x
    n = r.randint(5, 15)
    data = list(range(n))
    skl = SortedKeyList(data, key=key)
    result = list(skl.irange(minimum=-14.5, maximum=-11.5))
    expected = [14, 13, 12]
    assert result == expected

def test_prop_irange_exclusive_bounds_seed1():
    prop_irange_exclusive_bounds(random.Random(1))

def test_prop_irange_exclusive_bounds_seed2():
    prop_irange_exclusive_bounds(random.Random(2))
