"""Test SortedList for injected bugs at risk points."""
from sortedcontainers import *
import random
import pytest
from hypothesis import given, settings, strategies as st
from sortedcontainers import SortedList
from itertools import chain

class RefSortedSet:
    """Reference implementation for testing SortedList behavior."""

    def __init__(self, iterable=None):
        self._items = sorted(list(iterable) if iterable else [])

    def add(self, value):
        if value not in self._items:
            self._items.append(value)
            self._items.sort()

    def __contains__(self, value):
        return value in self._items

    def __len__(self):
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __getitem__(self, index):
        return self._items[index]

    def __eq__(self, other):
        if isinstance(other, RefSortedSet):
            return self._items == other._items
        return list(self) == other

    def count(self, value):
        return self._items.count(value)

    def bisect_left(self, value):
        import bisect
        return bisect.bisect_left(self._items, value)

    def bisect_right(self, value):
        import bisect
        return bisect.bisect_right(self._items, value)

    def clear(self):
        self._items = []

    def copy(self):
        return RefSortedSet(self._items[:])

def prop_init_with_iterable(r):
    """SortedList.__init__ with iterable should initialize sorted list correctly."""
    size = r.randint(0, 20)
    values = [r.randint(0, 100) for _ in range(size)]
    sl = SortedList(values)
    ref = RefSortedSet(values)
    assert len(sl) == len(ref), f'Length mismatch: {len(sl)} vs {len(ref)}'
    assert list(sl) == list(ref), f'Content mismatch: {list(sl)} vs {list(ref)}'

def prop_init_empty(r):
    """SortedList.__init__ without iterable should create empty sorted list."""
    sl = SortedList()
    ref = RefSortedSet()
    assert len(sl) == 0
    assert list(sl) == []
    assert sl._len == 0
    assert sl._lists == []
    assert sl._maxes == []
    assert sl._index == []
    assert sl._offset == 0

def prop_new_no_key(r):
    """SortedList.__new__ with key=None should return SortedList instance."""
    sl = SortedList()
    assert isinstance(sl, SortedList)
    assert sl.key is None

def prop_new_with_key(r):
    """SortedList.__new__ with key should return SortedKeyList instance."""
    sl = SortedList(key=lambda x: -x)
    assert isinstance(sl, SortedList)
    assert hasattr(sl, 'key')

def prop_init_key_none(r):
    """SortedList.__init__ with key=None should have key=None."""
    sl = SortedList([1, 2, 3], key=None)
    assert sl.key is None

def prop_clear_resets_state(r):
    """SortedList.clear() should reset all internal state to initial values."""
    size = r.randint(1, 50)
    values = [r.randint(0, 100) for _ in range(size)]
    sl = SortedList(values)
    assert sl._len == size
    assert len(sl._lists) > 0
    sl.clear()
    assert sl._len == 0
    assert sl._lists == []
    assert sl._maxes == []
    assert sl._index == []
    assert sl._offset == 0

def prop_add_increments_len(r):
    """SortedList.add() should increment _len by exactly 1."""
    sl = SortedList()
    for _ in range(r.randint(1, 10)):
        value = r.randint(0, 100)
        sl.add(value)
        assert sl._len == r.randint(1, 10), f'_len should be {r.randint(1, 10)}'

def prop_count_matches_reference(r):
    """SortedList.count() should match reference implementation."""
    size = r.randint(0, 20)
    values = [r.randint(0, 10) for _ in range(size)]
    sl = SortedList(values)
    ref = RefSortedSet(values)
    for val in range(15):
        assert sl.count(val) == ref.count(val), f'count({val}): {sl.count(val)} vs {ref.count(val)}'

def prop_bisect_left_matches_reference(r):
    """SortedList.bisect_left() should match reference implementation."""
    size = r.randint(0, 20)
    values = sorted([r.randint(0, 100) for _ in range(size)])
    sl = SortedList(values)
    ref = RefSortedSet(values)
    for val in range(105):
        sl_pos = sl.bisect_left(val)
        ref_pos = ref.bisect_left(val)
        assert sl_pos == ref_pos, f'bisect_left({val}): {sl_pos} vs {ref_pos}'

def prop_bisect_right_matches_reference(r):
    """SortedList.bisect_right() should match reference implementation."""
    size = r.randint(0, 20)
    values = sorted([r.randint(0, 100) for _ in range(size)])
    sl = SortedList(values)
    ref = RefSortedSet(values)
    for val in range(105):
        sl_pos = sl.bisect_right(val)
        ref_pos = ref.bisect_right(val)
        assert sl_pos == ref_pos, f'bisect_right({val}): {sl_pos} vs {ref_pos}'

def prop_len_consistency(r):
    """SortedList.__len__() should match len(list(sl))."""
    size = r.randint(0, 50)
    values = [r.randint(0, 100) for _ in range(size)]
    sl = SortedList(values)
    assert len(sl) == len(list(sl))
    assert sl.__len__() == len(sl)

def prop_clear_after_add(r):
    """SortedList.clear() after adding values should work correctly."""
    sl = SortedList()
    for _ in range(r.randint(1, 20)):
        sl.add(r.randint(0, 100))
    sl.clear()
    assert len(sl) == 0
    assert sl._len == 0
    assert sl._lists == []

def prop_init_empty_iterable(r):
    """SortedList.__init__ with empty iterable should create empty list."""
    sl = SortedList([])
    assert len(sl) == 0
    assert sl._len == 0

def prop_init_none_iterable(r):
    """SortedList.__init__ with None iterable should create empty list."""
    sl = SortedList(None)
    assert len(sl) == 0
    assert sl._len == 0

def prop_add_maintains_order(r):
    """SortedList.add() should maintain sorted order."""
    sl = SortedList()
    for _ in range(r.randint(5, 20)):
        sl.add(r.randint(0, 100))
    items = list(sl)
    assert items == sorted(items), f'Not sorted: {items}'

def prop_init_unsorted_sorted(r):
    """SortedList.__init__ with unsorted iterable should produce sorted result."""
    size = r.randint(5, 20)
    values = [r.randint(0, 100) for _ in range(size)]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values), f'Result not sorted: {items} vs {sorted(values)}'

def prop_init_with_duplicates(r):
    """SortedList.__init__ with duplicate values should preserve them."""
    values = [r.randint(0, 5) for _ in range(r.randint(5, 20))]
    sl = SortedList(values)
    for val in range(6):
        assert sl.count(val) == values.count(val), f'count({val}): {sl.count(val)} vs {values.count(val)}'

def prop_init_large_iterable(r):
    """SortedList.__init__ with large iterable should work correctly."""
    size = r.randint(100, 500)
    values = list(range(size))
    sl = SortedList(values)
    assert len(sl) == size
    assert list(sl) == list(range(size))

def prop_init_complex_iterable(r):
    """SortedList.__init__ with complex iterable should work correctly."""
    values = [r.randint(0, 10) for _ in range(r.randint(10, 30))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(items), f'Not sorted: {items}'
    for val in range(11):
        assert sl.count(val) == values.count(val), f'count({val}) mismatch'

def prop_init_single_element(r):
    """SortedList.__init__ with single element should work correctly."""
    sl = SortedList([42])
    assert len(sl) == 1
    assert sl[0] == 42
    assert sl._len == 1

def prop_init_two_elements(r):
    """SortedList.__init__ with two elements should work correctly."""
    sl = SortedList([3, 1])
    assert len(sl) == 2
    assert sl[0] == 1
    assert sl[1] == 3

def prop_init_stable_sort(r):
    """SortedList.__init__ should preserve relative order of equal elements."""
    values = [1, 2, 1, 3, 1, 2, 1]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(items)

def prop_init_negative_numbers(r):
    """SortedList.__init__ with negative numbers should work correctly."""
    values = [r.randint(-100, 100) for _ in range(r.randint(5, 20))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_mixed_numbers(r):
    """SortedList.__init__ with mixed positive and negative should work correctly."""
    values = [r.randint(-50, 50) for _ in range(r.randint(10, 30))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)
    assert items[0] <= items[-1]

def prop_init_floats(r):
    """SortedList.__init__ with floats should work correctly."""
    values = [r.uniform(0, 100) for _ in range(r.randint(5, 20))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_strings(r):
    """SortedList.__init__ with strings should work correctly."""
    values = [chr(r.randint(97, 122)) for _ in range(r.randint(5, 20))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_empty_strings(r):
    """SortedList.__init__ with empty string list should work correctly."""
    sl = SortedList([''])
    assert len(sl) == 1
    assert sl[0] == ''

def prop_init_with_none(r):
    """SortedList.__init__ with None in list should work correctly."""
    values = [None, 1, None, 2, None]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_mixed_comparable(r):
    """SortedList.__init__ with mixed comparable types should work correctly."""
    values = [r.randint(0, 10), r.uniform(0, 10)]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_range_object(r):
    """SortedList.__init__ with range object should work correctly."""
    size = r.randint(1, 20)
    sl = SortedList(range(size))
    assert len(sl) == size
    assert list(sl) == list(range(size))

def prop_init_reversed_range(r):
    """SortedList.__init__ with reversed range should work correctly."""
    size = r.randint(1, 20)
    sl = SortedList(reversed(range(size)))
    assert len(sl) == size
    assert list(sl) == list(range(size))

def prop_init_generator(r):
    """SortedList.__init__ with generator should work correctly."""
    size = r.randint(1, 20)

    def gen():
        for i in range(size):
            yield r.randint(0, 100)
    sl = SortedList(gen())
    items = list(sl)
    assert items == sorted([r.randint(0, 100) for _ in range(size)])

def prop_init_set(r):
    """SortedList.__init__ with set should work correctly."""
    size = r.randint(1, 20)
    values = set((r.randint(0, 100) for _ in range(size)))
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_tuple(r):
    """SortedList.__init__ with tuple should work correctly."""
    values = tuple((r.randint(0, 100) for _ in range(r.randint(5, 20))))
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_list_of_lists(r):
    """SortedList.__init__ with list of lists should work correctly."""
    values = [[r.randint(0, 5), r.randint(0, 5)] for _ in range(r.randint(5, 15))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def prop_init_list_of_tuples(r):
    """SortedList.__init__ with list of tuples should work correctly."""
    values = [(r.randint(0, 5), r.randint(0, 5)) for _ in range(r.randint(5, 15))]
    sl = SortedList(values)
    items = list(sl)
    assert items == sorted(values)

def test_prop_bisect_left_matches_reference_seed31():
    prop_bisect_left_matches_reference(random.Random(31))

def test_prop_bisect_left_matches_reference_seed86():
    prop_bisect_left_matches_reference(random.Random(86))
