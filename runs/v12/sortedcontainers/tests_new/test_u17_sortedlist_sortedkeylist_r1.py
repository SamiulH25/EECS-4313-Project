"""Tests for SortedKeyList with focus on risk points in __init__, __new__, clear, add, _expand, update."""
from sortedcontainers import *
import random
from hypothesis import given, strategies as st
from hypothesis import settings
import pytest
from operator import neg, itemgetter
from sortedcontainers import SortedKeyList, SortedList

def modulo(val):
    """Key function for testing."""
    return val % 10

class ReferenceSortedKeyList:
    """Simple reference implementation for testing SortedKeyList behavior."""

    def __init__(self, iterable=None, key=None):
        self._key = key or (lambda x: x)
        self._values = []
        if iterable is not None:
            for v in iterable:
                self._values.append(v)
        self._values.sort(key=self._key)

    def add(self, value):
        self._values.append(value)
        self._values.sort(key=self._key)

    def clear(self):
        self._values.clear()

    def update(self, iterable):
        for v in iterable:
            self._values.append(v)
        self._values.sort(key=self._key)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def __contains__(self, value):
        return any((self._key(v) == self._key(value) for v in self._values))

    def count(self, value):
        return sum((1 for v in self._values if self._key(v) == self._key(value)))

def prop_init_and_clear_consistency(r):
    """__init__ and clear should produce observable identical states."""
    n = r.randint(0, 100)
    values = list(range(n))
    key = r.choice([lambda x: x, neg, modulo])
    skl1 = SortedKeyList(values, key=key)
    skl1.clear()
    skl2 = SortedKeyList(values, key=key)
    assert len(skl1) == len(skl2), f'len mismatch after clear: {len(skl1)} vs {len(skl2)}'
    assert list(skl1) == list(skl2), f'contents mismatch after clear'
    assert skl1.key == skl2.key, f'key mismatch'
    assert skl1._len == skl2._len, f'_len mismatch: {skl1._len} vs {skl2._len}'

def prop_len_after_operations(r):
    """_len should match actual element count after all operations."""
    key = r.choice([lambda x: x, neg])
    ops = r.randint(0, 15)
    skl = SortedKeyList(key=key)
    ref = ReferenceSortedKeyList(key=key)
    for _ in range(ops):
        n = r.randint(0, 10)
        if r.random() < 0.3:
            val = r.randint(-10, 10)
            skl.add(val)
            ref.add(val)
        elif r.random() < 0.4:
            vals = [r.randint(-10, 10) for _ in range(n)]
            skl.update(vals)
            ref.update(vals)
        else:
            skl.clear()
            ref.clear()
    assert len(skl) == len(ref), f'len mismatch: {len(skl)} vs {len(ref)}'
    assert list(skl) == list(ref), f'contents mismatch'
    assert skl._len == len(skl), f'_len ({skl._len}) != len() ({len(skl)})'

def prop_clear_resets_len(r):
    """clear() must set _len to exactly 0."""
    n = r.randint(1, 50)
    values = [r.randint(0, 100) for _ in range(n)]
    key = r.choice([lambda x: x, neg])
    skl = SortedKeyList(values, key=key)
    assert skl._len == n, f'Initial _len should be {n}, got {skl._len}'
    skl.clear()
    assert skl._len == 0, f'After clear, _len should be 0, got {skl._len}'
    assert len(skl) == 0, f'After clear, len() should be 0, got {len(skl)}'
    assert skl._lists == [], f'_lists should be empty after clear'
    assert skl._keys == [], f'_keys should be empty after clear'
    assert skl._maxes == [], f'_maxes should be empty after clear'

def prop_init_no_iterable_sets_len_zero(r):
    """__init__ with no iterable should set _len to 0."""
    key = r.choice([lambda x: x, neg, modulo])
    skl = SortedKeyList(key=key)
    assert skl._len == 0, f'_len should be 0 when no iterable, got {skl._len}'
    assert len(skl) == 0, f'len() should be 0, got {len(skl)}'
    assert skl._lists == [], f'_lists should be empty'
    assert skl._keys == [], f'_keys should be empty'
    assert skl._maxes == [], f'_maxes should be empty'

def prop_add_increments_len_correctly(r):
    """add() should increment _len by exactly 1."""
    key = r.choice([lambda x: x, neg])
    skl = SortedKeyList(key=key)
    initial_len = len(skl)
    for _ in range(r.randint(1, 10)):
        val = r.randint(-100, 100)
        skl.add(val)
    assert skl._len == initial_len + r.randint(1, 10), f'_len should increase by number of adds'
    assert len(skl) == skl._len, f'_len ({skl._len}) should match len() ({len(skl)})'

def prop_update_with_key_function(r):
    """update() with key function should maintain sorted order by key."""
    key = neg
    values = [r.randint(0, 20) for _ in range(r.randint(1, 15))]
    skl = SortedKeyList(key=key)
    skl.update(values)
    keys = [key(v) for v in skl]
    assert keys == sorted(keys, reverse=True), f'Keys not sorted descending: {keys}'
    ref = ReferenceSortedKeyList(values, key=key)
    assert list(skl) == list(ref), f'Contents mismatch: {list(skl)} vs {list(ref)}'

def prop_expand_triggers_at_boundary(r):
    """_expand should trigger when length exceeds load factor threshold."""
    load_factor = SortedKeyList.DEFAULT_LOAD_FACTOR
    values = list(range(1900))
    key = lambda x: x
    skl = SortedKeyList(values, key=key)
    initial_num_lists = len(skl._lists)
    new_values = list(range(1900, 2100))
    skl.update(new_values)
    assert len(skl._lists) >= initial_num_lists, f'Should have expanded: {len(skl._lists)} lists'

def prop_update_threshold_boundary(r):
    """update() threshold condition at boundary values."""
    base_len = r.randint(1, 50)
    values = [r.randint(0, 100) for _ in range(base_len)]
    skl = SortedKeyList(values)
    test_values = [r.randint(0, 100) for _ in range(base_len)]
    skl.clear()
    skl.update(test_values[:base_len // 4])
    additional = [r.randint(0, 100) for _ in range(base_len // 4)]
    skl.update(additional)
    assert len(skl) == len(test_values), f'_len should be updated correctly'

def prop_offset_is_zero_after_init(r):
    """_offset should be 0 after __init__."""
    n = r.randint(0, 50)
    values = list(range(n))
    key = r.choice([lambda x: x, neg, modulo])
    skl = SortedKeyList(values, key=key)
    assert skl._offset == 0, f'_offset should be 0 after init, got {skl._offset}'
    skl.clear()
    assert skl._offset == 0, f'_offset should remain 0 after clear'

def prop_init_with_empty_iterable(r):
    """__init__ with empty iterable should work correctly."""
    key = r.choice([lambda x: x, neg])
    skl = SortedKeyList([], key=key)
    assert len(skl) == 0
    assert skl._len == 0
    assert skl._lists == []
    assert skl._keys == []
    assert skl._maxes == []
    assert skl._index == []
    skl.add(42)
    assert len(skl) == 1
    assert list(skl) == [42]

def prop_contains_and_len_agree_after_update(r):
    """After update, len() and __contains__ should be consistent."""
    key = r.choice([lambda x: x, neg])
    values = [r.randint(0, 100) for _ in range(r.randint(0, 20))]
    skl = SortedKeyList(key=key)
    skl.update(values)
    assert len(skl) == skl._len
    for v in values[:min(5, len(values))]:
        assert v in skl, f'{v} should be in list after update'
    for v in range(101):
        if v not in values:
            assert v not in skl, f'{v} should not be in list'

def prop_update_with_single_value(r):
    """update() with single value should work correctly."""
    key = r.choice([lambda x: x, neg])
    value = r.randint(0, 100)
    skl = SortedKeyList(key=key)
    skl.update([value])
    assert len(skl) == 1
    assert list(skl) == [value]
    assert skl._len == 1

def prop_init_key_attribute_set_correctly(r):
    """__init__ should set key attribute correctly."""
    key_func = r.choice([lambda x: x, neg, modulo, itemgetter(0)])
    skl = SortedKeyList(key=key_func)
    assert skl.key == key_func, f'key should be {key_func}, got {skl.key}'
    assert callable(skl.key)
    skl.add(5)
    skl.add(3)
    skl.add(7)
    keys = [skl.key(v) for v in skl]
    assert keys == sorted(keys), f'Keys not sorted: {keys}'

def prop_add_with_custom_key(r):
    """add() with custom key function should sort by key."""
    key = neg
    values = [r.randint(0, 20) for _ in range(r.randint(1, 10))]
    skl = SortedKeyList(key=key)
    for v in values:
        skl.add(v)
    result = list(skl)
    assert result == sorted(values, key=key), f'Not sorted by key: {result}'

def prop_update_preserves_duplicates_with_key(r):
    """update() with key function should preserve duplicates correctly."""
    key = lambda x: x % 5
    values = [r.randint(0, 20) for _ in range(r.randint(1, 15))]
    skl = SortedKeyList(key=key)
    skl.update(values)
    for v in values:
        assert v in skl, f'{v} missing from list'
    assert len(skl) == len(values), f'Length mismatch: {len(skl)} vs {len(values)}'

def prop_clear_preserves_key_attribute(r):
    """clear() should preserve the key attribute."""
    key_func = neg
    values = [r.randint(0, 50) for _ in range(r.randint(1, 20))]
    skl = SortedKeyList(values, key=key_func)
    original_key = skl.key
    skl.clear()
    assert skl.key == original_key, f'key should be preserved after clear'
    assert len(skl) == 0

def test_prop_update_preserves_duplicates_with_key_seed0():
    prop_update_preserves_duplicates_with_key(random.Random(0))

def test_prop_update_preserves_duplicates_with_key_seed1():
    prop_update_preserves_duplicates_with_key(random.Random(1))
