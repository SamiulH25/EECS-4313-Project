from sortedcontainers import SortedKeyList
from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import random
from .context import sortedcontainers
from sortedcontainers import SortedList, SortedKeyList
from itertools import chain, repeat
import pytest

def modulo(val):
    return val % 10


class TestSortedKeyListInit:
    def test_init_with_iterable(self):
        slt = SortedKeyList([3, 1, 2], key=lambda x: -x)
        assert list(slt) == [3, 2, 1]

    def test_init_without_iterable(self):
        slt = SortedKeyList()
        assert len(slt) == 0
        assert slt._lists == []
        assert slt._keys == []
        assert slt._maxes == []
        assert slt._index == []

    def test_init_empty_iterable(self):
        slt = SortedKeyList([], key=lambda x: -x)
        assert len(slt) == 0
        assert slt._lists == []

    def test_init_preserves_key_function(self):
        slt = SortedKeyList(key=modulo)
        assert slt.key == modulo


class TestSortedKeyListClear:
    def test_clear_empty(self):
        slt = SortedKeyList()
        slt.clear()
        assert slt._len == 0
        assert slt._lists == []
        assert slt._keys == []
        assert slt._maxes == []
        assert slt._index == []

    def test_clear_non_empty(self):
        slt = SortedKeyList([3, 1, 2], key=lambda x: -x)
        slt.clear()
        assert slt._len == 0
        assert slt._lists == []
        assert slt._keys == []
        assert slt._maxes == []
        assert slt._index == []

    def test_clear_after_adds(self):
        slt = SortedKeyList()
        slt.add(5)
        slt.add(1)
        slt.add(3)
        slt.clear()
        assert len(list(slt)) == 0


class TestSortedKeyListAdd:
    def test_add_first_element(self):
        slt = SortedKeyList(key=lambda x: -x)
        slt.add(5)
        assert list(slt) == [5]
        assert slt._len == 1
        assert slt._maxes == [-5]

    def test_add_second_element(self):
        slt = SortedKeyList(key=lambda x: -x)
        slt.add(5)
        slt.add(3)
        assert list(slt) == [5, 3]
        assert slt._len == 2
        assert slt._maxes == [-3, -5]

    def test_add_many_elements(self):
        slt = SortedKeyList(key=lambda x: -x)
        for i in range(100):
            slt.add(i)
        expected = list(range(100, -1, -1))
        assert list(slt) == expected
        assert slt._len == 100

    def test_add_duplicate_values(self):
        slt = SortedKeyList(key=lambda x: -x)
        slt.add(5)
        slt.add(5)
        slt.add(5)
        assert list(slt) == [5, 5, 5]
        assert slt._len == 3

    def test_add_updates_len_correctly(self):
        slt = SortedKeyList()
        assert slt._len == 0
        slt.add(1)
        assert slt._len == 1
        slt.add(2)
        assert slt._len == 2
        slt.add(3)
        assert slt._len == 3


class TestSortedKeyListExpandBoundary:
    def test_expand_threshold_exact(self):
        """Test boundary condition where length equals load factor."""
        slt = SortedKeyList()
        slt._reset(3)
        # Add exactly 3 elements (load factor)
        for i in range(3):
            slt.add(i)
        # Should not expand yet (3 is not > 6)
        assert len(slt._lists) == 1
        # Add one more to trigger expansion (4 > 6? No. Need 7)
        slt.add(4)
        assert len(slt._lists) == 1

    def test_expand_threshold_exceeded(self):
        """Test when length exceeds double the load factor."""
        slt = SortedKeyList()
        slt._reset(3)
        # Double load factor is 6
        for i in range(7):
            slt.add(i)
        # Should have expanded into 2 lists
        assert len(slt._lists) == 2

    def test_expand_boundary_one_over(self):
        """Test expansion at exact threshold + 1."""
        slt = SortedKeyList()
        slt._reset(3)
        # Add 6 items (exactly double load factor)
        for i in range(6):
            slt.add(i)
        assert len(slt._lists) == 1
        # Add one more should trigger expansion
        slt.add(6)
        assert len(slt._lists) == 2

    def test_expand_half_split_position(self):
        """Test that split happens at correct position."""
        slt = SortedKeyList()
        slt._reset(3)
        for i in range(7):
            slt.add(i)
        # Should be two lists of roughly equal size
        assert len(slt._lists[0]) <= 3
        assert len(slt._lists[1]) <= 3


class TestSortedKeyListUpdate:
    def test_update_small_list(self):
        slt = SortedKeyList(key=lambda x: -x)
        slt.update([3, 1, 2])
        assert list(slt) == [3, 2, 1]
        assert slt._len == 3

    def test_update_large_list_triggers_merge(self):
        """When new values are large relative to existing, merge and resort."""
        slt = SortedKeyList([100, 200, 300], key=lambda x: -x)
        slt.update([1, 2, 3, 4, 5])
        # Should be merged and sorted
        assert list(slt) == [100, 300, 200, 5, 4, 3, 2, 1]

    def test_update_empty_list(self):
        slt = SortedKeyList([1, 2, 3], key=lambda x: -x)
        slt.update([])
        assert list(slt) == [1, 2, 3]
        assert slt._len == 3

    def test_update_boundary_ratio(self):
        """Test the 4x ratio boundary for triggering merge."""
        slt = SortedKeyList([1, 2, 3, 4, 5], key=lambda x: -x)
        # Current len = 5, need 4*values >= 5 => values >= 2
        slt.update([6, 7])
        assert list(slt)[0] == 1

    def test_update_preserves_order(self):
        """Test that update maintains sorted order."""
        slt = SortedKeyList([5, 3, 1], key=lambda x: -x)
        slt.update([4, 2])
        assert list(slt) == [5, 4, 3, 2, 1]


class TestSortedKeyListConsistency:
    def test_add_then_clear_restores_empty(self):
        slt = SortedKeyList()
        slt.add(1)
        slt.add(2)
        slt.add(3)
        slt.clear()
        assert len(list(slt)) == 0

    def test_update_then_clear(self):
        slt = SortedKeyList()
        slt.update([1, 2, 3])
        slt.clear()
        assert len(list(slt)) == 0

    def test_multiple_adds_increments_len(self):
        slt = SortedKeyList()
        for i in range(10):
            slt.add(i)
        assert slt._len == 10

    def test_multiple_updates_increments_len(self):
        slt = SortedKeyList()
        slt.update([1, 2, 3])
        slt.update([4, 5, 6])
        assert slt._len == 6

    def test_expansion_updates_maxes(self):
        slt = SortedKeyList()
        slt._reset(3)
        for i in range(7):
            slt.add(i)
        # After expansion, maxes should have 2 entries
        assert len(slt._maxes) == 2


class TestSortedKeyListDifferential:
    @pytest.mark.parametrize("size", [0, 1, 2, 5, 10, 50])
    def test_random_operations_match_reference(self, size):
        """Compare SortedKeyList against a reference implementation using identity key."""
        random.seed(42)
        data = [random.randint(-100, 100) for _ in range(size)]
        operations = ['add', 'remove', 'clear', 'update']
        
        skl = SortedKeyList()
        ref = []
        
        for op in operations:
            if op == 'add':
                val = random.choice(data)
                skl.add(val)
                ref.append(val)
            elif op == 'remove':
                if ref:
                    idx_to_remove = random.randint(0, len(ref) - 1)
                    remove_val = ref[idx_to_remove]
                    try:
                        skl.remove(remove_val)
                    except ValueError:
                        pass
                    ref.pop(idx_to_remove)
            elif op == 'clear':
                skl.clear()
                ref.clear()
            elif op == 'update':
                vals = [random.choice(data) for _ in range(random.randint(0, 5))]
                skl.update(vals)
                ref.extend(vals)
        
        # Sort reference to match sorted behavior
        assert list(skl) == sorted(ref)

    @pytest.mark.parametrize("size", [0, 1, 2, 5, 10])
    def test_random_operations_with_key(self, size):
        """Compare SortedKeyList with custom key against reference."""
        random.seed(42)
        data = [random.randint(-100, 100) for _ in range(size)]
        key_func = lambda x: x % 10
        
        skl = SortedKeyList(key=key_func)
        ref = []
        
        for val in data:
            skl.add(val)
            ref.append(val)
        
        # Check that iteration produces values in key-sorted order
        skl_list = list(skl)
        ref_sorted = sorted(ref, key=key_func)
        assert skl_list == ref_sorted

    def test_add_and_remove_consistency(self):
        """Adding then removing same value should restore state."""
        skl = SortedKeyList()
        skl.add(5)
        skl.add(3)
        skl.add(1)
        skl.remove(3)
        assert list(skl) == [5, 1]
        assert skl._len == 2

    def test_update_and_remove_consistency(self):
        """Updating then removing should work correctly."""
        skl = SortedKeyList()
        skl.update([5, 3, 1])
        skl.remove(3)
        assert list(skl) == [5, 1]
        assert skl._len == 2